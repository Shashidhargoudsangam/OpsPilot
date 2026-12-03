"""Combined dashboard integration tests."""

from dataclasses import replace
from unittest.mock import Mock, patch

import pytest

from app.config import AppConfig
from app.dashboard_service import (
    sanitize_display,
    make_dashboard_clients,
    submit_dashboard_incident,
    browse_dashboard_reports,
    read_dashboard_report
)


@pytest.fixture
def dashboard_config():

    return AppConfig(
        mode="local",
        aws_region="ap-southeast-2",
        log_group="/opspilot/payment-service",
        report_bucket="opspilot-test-reports",
        routing_mode="legacy",
        log_lookback_minutes=60,
        max_log_events=100
    )


def test_dashboard_redaction():

    value = {
        "nested": [
            "password=DemoPrivate123",
            {"message": "token=DemoToken456"}
        ]
    }

    result = sanitize_display(value)

    assert "DemoPrivate123" not in str(result)
    assert "DemoToken456" not in str(result)
    assert "DemoPrivate123" in str(value)


def test_dashboard_local_clients(dashboard_config):

    with patch(
        "app.dashboard_service.boto3.Session"
    ) as session:

        assert make_dashboard_clients(
            dashboard_config
        ) == (None, None)

    session.assert_not_called()


@pytest.mark.parametrize(
    "action", ["clients", "browse", "retrieve", "submit"]
)
def test_dashboard_cloud_approval(
    dashboard_config, action
):

    config = replace(
        dashboard_config, mode="hybrid"
    )

    with patch(
        "app.dashboard_service.boto3.Session"
    ) as session, patch(
        "app.dashboard_service.create_s3_client"
    ) as s3:

        with pytest.raises(ValueError):

            if action == "clients":
                make_dashboard_clients(config)

            elif action == "browse":
                browse_dashboard_reports(config)

            elif action == "retrieve":
                read_dashboard_report("INC-001", config)

            else:
                submit_dashboard_incident(
                    "INC-001",
                    "payment",
                    "high",
                    "Database failure",
                    config
                )

    session.assert_not_called()
    s3.assert_not_called()


def test_dashboard_approved_clients(dashboard_config):

    config = replace(
        dashboard_config, mode="hybrid"
    )

    with patch(
        "app.dashboard_service.boto3.Session"
    ) as session, patch(
        "app.dashboard_service.create_s3_client"
    ) as s3:

        logs, storage = make_dashboard_clients(
            config,
            cloud_approved=True
        )

    assert logs is session.return_value.client.return_value
    assert storage is s3.return_value


@pytest.mark.parametrize("mode", ["local", "hybrid"])
def test_dashboard_submit(dashboard_config, mode):

    config = replace(dashboard_config, mode=mode)

    clients = (
        (None, None)
        if mode == "local"
        else (Mock(), Mock())
    )

    expected = {
        "status": "completed",
        "persistence_status": "saved"
    }

    with patch(
        "app.dashboard_service.make_dashboard_clients",
        return_value=clients
    ), patch(
        "app.dashboard_service.process_routed_incident",
        return_value=expected
    ) as process:

        result = submit_dashboard_incident(
            "INC-001",
            "payment",
            "high",
            "Database failure",
            config,
            cloud_approved=True
        )

    assert result == expected

    args, kwargs = process.call_args

    assert args[0].incident_id == "INC-001"
    assert args[1] == config
    assert kwargs["cloudwatch_client"] is clients[0]
    assert kwargs["s3_client"] is clients[1]


@pytest.mark.parametrize(
    "incident_id",
    ["../unsafe", "INC/001", "AKIAABCDEFGHIJKLMNOP"]
)
def test_dashboard_invalid_identifier(
    dashboard_config, incident_id
):

    with patch(
        "app.dashboard_service.make_dashboard_clients"
    ) as clients:

        with pytest.raises(ValueError):

            submit_dashboard_incident(
                incident_id,
                "payment",
                "high",
                "Database failure",
                dashboard_config
            )

    clients.assert_not_called()


def test_dashboard_local_listing(dashboard_config):

    with patch(
        "app.dashboard_service.list_ai_reports",
        return_value=[{"incident_id": "INC-001"}]
    ):

        result = browse_dashboard_reports(
            dashboard_config
        )

    assert result["success"] is True
    assert result["data"]["report_count"] == 1


def test_dashboard_local_retrieval(dashboard_config):

    with patch(
        "app.dashboard_service.read_ai_report",
        return_value={"incident_id": "INC-001"}
    ):

        result = read_dashboard_report(
            "INC-001", dashboard_config
        )

    assert result["success"] is True
    assert result["data"]["incident_id"] == "INC-001"


def test_dashboard_cloud_listing(dashboard_config):

    config = replace(
        dashboard_config, mode="hybrid"
    )

    with patch(
        "app.dashboard_service.create_s3_client"
    ) as client, patch(
        "app.dashboard_service.list_reports_safely",
        return_value={"success": True}
    ) as listing:

        result = browse_dashboard_reports(
            config, cloud_approved=True
        )

    listing.assert_called_once_with(
        client.return_value,
        config.report_bucket,
        max_reports=100,
        max_pages=5
    )

    assert result["success"] is True


def test_dashboard_cloud_retrieval(dashboard_config):

    config = replace(
        dashboard_config, mode="hybrid"
    )

    with patch(
        "app.dashboard_service.create_s3_client"
    ) as client, patch(
        "app.dashboard_service.retrieve_report_safely",
        return_value={"success": True}
    ) as retrieve:

        result = read_dashboard_report(
            "INC-001",
            config,
            cloud_approved=True
        )

    retrieve.assert_called_once_with(
        client.return_value,
        config.report_bucket,
        "INC-001"
    )

    assert result["success"] is True


def test_dashboard_streamlit_startup(monkeypatch):

    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("OPSPILOT_MODE", "local")
    monkeypatch.setenv("OPSPILOT_ROUTING_MODE", "legacy")
    monkeypatch.setenv("OPSPILOT_LOG_LOOKBACK_MINUTES", "60")
    monkeypatch.setenv("OPSPILOT_MAX_LOG_EVENTS", "100")

    with patch(
        "app.dashboard_service.boto3.Session"
    ) as session:

        app = AppTest.from_file(
            "dashboard.py"
        ).run(timeout=20)

    assert not app.exception
    assert app.title[0].value == "🚨 OpsPilot"
    session.assert_not_called()


@pytest.fixture(autouse=True)
def disable_dashboard_test_telemetry():

    with patch(
        "app.observability.record_safely"
    ):
        yield
