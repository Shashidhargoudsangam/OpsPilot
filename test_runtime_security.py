"""Day 39 filesystem and redaction regression tests."""

import os
import stat

import pytest

from app.runtime_security import (
    secure_directory,
    secure_existing_file,
    secure_runtime_file
)
from app.evidence_security import redact_sensitive_text


def test_private_directory(tmp_path):
    directory = tmp_path / "logs"
    secure_directory(directory)
    assert stat.S_IMODE(
        directory.stat().st_mode
    ) == 0o700


def test_existing_directory_permissions(tmp_path):
    directory = tmp_path / "logs"
    directory.mkdir(mode=0o755)
    secure_directory(directory)
    assert stat.S_IMODE(
        directory.stat().st_mode
    ) == 0o700


def test_private_file(tmp_path):
    path = tmp_path / "logs" / "events.jsonl"
    secure_runtime_file(path)
    assert path.is_file()
    assert stat.S_IMODE(
        path.stat().st_mode
    ) == 0o600


def test_existing_content_preserved(tmp_path):
    path = tmp_path / "report.json"
    path.write_text("original")
    path.chmod(0o644)
    secure_existing_file(path)
    assert path.read_text() == "original"
    assert stat.S_IMODE(
        path.stat().st_mode
    ) == 0o600


def test_missing_file(tmp_path):
    path = tmp_path / "missing.json"
    assert secure_existing_file(path) is False
    assert not path.exists()


def test_directory_symlink(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "logs"
    link.symlink_to(target, target_is_directory=True)

    with pytest.raises(ValueError):
        secure_directory(link)


def test_file_symlink(tmp_path):
    target = tmp_path / "target"
    target.write_text("protected")
    link = tmp_path / "events.jsonl"
    link.symlink_to(target)

    with pytest.raises(ValueError):
        secure_existing_file(link)

    assert target.read_text() == "protected"


def test_dangling_symlink(tmp_path):
    link = tmp_path / "events.jsonl"
    link.symlink_to(tmp_path / "missing")

    with pytest.raises(ValueError):
        secure_existing_file(link)


def test_hard_link(tmp_path):
    target = tmp_path / "target"
    target.write_text("protected")
    link = tmp_path / "alias"
    os.link(target, link)

    with pytest.raises(ValueError):
        secure_existing_file(link)


def test_directory_used_as_file(tmp_path):
    with pytest.raises(ValueError):
        secure_existing_file(tmp_path)


def test_file_used_as_directory(tmp_path):
    path = tmp_path / "file"
    path.write_text("data")

    with pytest.raises((ValueError, OSError)):
        secure_directory(path)


@pytest.mark.parametrize("token", [
    "ghp_" + "A" * 36,
    "gho_" + "B" * 36,
    "github_pat_" + "C" * 40,
    "AIza" + "D" * 35,
    "sk-" + "E" * 40,
    "sk-proj-" + "F" * 40
])
def test_additional_token_redaction(token):
    result = redact_sensitive_text(
        "Diagnostic value: " + token
    )
    assert token not in result
    assert "[REDACTED]" in result


def test_normal_text_preserved():
    text = "Database connection timed out."
    assert redact_sensitive_text(text) == text



import json

from app.runtime_security import open_private_file
from app import report_storage
from app import observability


def test_secure_exclusive_write(tmp_path):
    path = tmp_path / "report.json"

    with open_private_file(path, "x", encoding="utf-8") as file:
        file.write("original")

    assert stat.S_IMODE(path.stat().st_mode) == 0o600

    with pytest.raises(FileExistsError):
        open_private_file(path, "x", encoding="utf-8")

    assert path.read_text() == "original"


@pytest.mark.parametrize("mode", ["r", "rb", "a", "x"])
def test_private_open_rejects_symlink(tmp_path, mode):
    target = tmp_path / "target"
    target.write_text("protected")

    link = tmp_path / "link"
    link.symlink_to(target)

    with pytest.raises((OSError, ValueError)):
        open_private_file(link, mode)

    assert target.read_text() == "protected"


def test_private_open_rejects_hard_link(tmp_path):
    target = tmp_path / "target"
    target.write_text("protected")

    link = tmp_path / "link"
    os.link(target, link)

    with pytest.raises(ValueError):
        open_private_file(link, "rb")


def test_private_open_rejects_fifo(tmp_path):
    path = tmp_path / "pipe"
    os.mkfifo(path)

    with pytest.raises(ValueError):
        open_private_file(path, "rb")


def test_private_open_rejects_invalid_mode(tmp_path):
    with pytest.raises(ValueError):
        open_private_file(tmp_path / "file", "w")


def test_bounded_report_valid(tmp_path):
    path = tmp_path / "report.json"
    path.write_text('{"incident_id": "INC-001"}')

    assert report_storage.read_bounded_report(path) == {
        "incident_id": "INC-001"
    }


@pytest.mark.parametrize("content", [
    "[]",
    "null",
    "123",
    "true",
    '"text"',
    "{invalid"
])
def test_bounded_report_invalid_structure(tmp_path, content):
    path = tmp_path / "report.json"
    path.write_text(content)

    with pytest.raises(ValueError):
        report_storage.read_bounded_report(path)


def test_oversized_report(tmp_path):
    path = tmp_path / "large.json"

    path.write_bytes(
        b"A" * (report_storage.MAX_LOCAL_REPORT_BYTES + 1)
    )

    with pytest.raises(ValueError):
        report_storage.read_bounded_report(path)


def test_invalid_report_encoding(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_bytes(bytes([255, 254, 253]))

    with pytest.raises(ValueError):
        report_storage.read_bounded_report(path)


def test_report_listing_skips_unsafe_files(tmp_path, monkeypatch):
    directory = tmp_path / "reports"
    directory.mkdir()

    monkeypatch.setattr(
        report_storage, "REPORT_DIR", directory
    )

    valid = directory / "INC-001.json"

    valid.write_text(json.dumps({
        "incident_id": "INC-001",
        "created_at": "2026-12-04T00:00:00+00:00",
        "status": "completed"
    }))

    (directory / "INC-002.json").write_text("[]")

    external = tmp_path / "external.json"
    external.write_text('{"incident_id": "external"}')

    (directory / "INC-003.json").symlink_to(external)

    os.link(external, directory / "INC-004.json")

    reports = report_storage.list_ai_reports()

    assert len(reports) == 1
    assert reports[0]["incident_id"] == "INC-001"


def test_report_retrieval_rejects_symlink(tmp_path, monkeypatch):
    directory = tmp_path / "reports"
    directory.mkdir()

    monkeypatch.setattr(
        report_storage, "REPORT_DIR", directory
    )

    target = tmp_path / "external.json"
    target.write_text('{"secret": "synthetic"}')

    (directory / "INC-001.json").symlink_to(target)

    with pytest.raises((OSError, ValueError)):
        report_storage.read_ai_report("INC-001")


def test_monitoring_reader_skips_symlink(tmp_path, monkeypatch):
    target = tmp_path / "external.jsonl"
    target.write_text("protected")

    link = tmp_path / "operations.jsonl"
    link.symlink_to(target)

    monkeypatch.setattr(
        observability, "EVENT_FILE", link
    )

    assert observability.read_recent_events() == []


def test_monitoring_writer_rejects_symlink(tmp_path, monkeypatch):
    target = tmp_path / "external.jsonl"
    target.write_text("protected")

    link = tmp_path / "operations.jsonl"
    link.symlink_to(target)

    monkeypatch.setattr(
        observability, "EVENT_FILE", link
    )

    with pytest.raises((OSError, ValueError)):
        observability.get_event_logger()

    assert target.read_text() == "protected"


def test_private_rotating_log_permissions(tmp_path):
    import logging

    path = tmp_path / "operations.jsonl"

    handler = observability.PrivateRotatingFileHandler(
        path,
        maxBytes=100,
        backupCount=2,
        encoding="utf-8"
    )

    try:
        for index in range(10):
            handler.emit(logging.LogRecord(
                "security-test",
                logging.INFO,
                __file__,
                1,
                "Synthetic event " + str(index) + "A" * 40,
                (),
                None
            ))
    finally:
        handler.close()

    files = list(tmp_path.glob("operations.jsonl*"))

    assert len(files) == 3

    for file in files:
        assert stat.S_IMODE(file.stat().st_mode) == 0o600
