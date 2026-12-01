"""Configuration-based report persistence for OpsPilot."""

from app.config import AppConfig
from app.report_storage import save_configured_report
from app.s3_storage import upload_report_safely


def persist_local_report(result: dict) -> dict:
    """Persist a report using local JSON storage."""

    response = {
        "backend": "local",
        "status": "failed",
        "location": None,
        "error": None
    }

    try:
        saved_path = save_configured_report(result)

    except FileExistsError:
        response["status"] = "duplicate"
        response["error"] = {
            "code": "DuplicateReport",
            "message": "A report already exists for this incident."
        }

    except ValueError:
        response["status"] = "rejected"
        response["error"] = {
            "code": "ReportValidationFailed",
            "message": "The investigation report failed validation."
        }

    except OSError:
        response["error"] = {
            "code": "ReportStorageFailed",
            "message": "The investigation report could not be saved."
        }

    except Exception:
        response["status"] = "outcome_unknown"
        response["error"] = {
            "code": "UnexpectedLocalStorageFailure",
            "message": "Local report persistence could not be verified."
        }

    else:
        try:
            location = str(saved_path)

        except Exception:
            response["status"] = "outcome_unknown"
            response["error"] = {
                "code": "UnexpectedLocalStorageFailure",
                "message": "Local report persistence could not be verified."
            }

        else:
            response["status"] = "saved"
            response["location"] = location

    return response


def persist_cloud_report(
    result: dict,
    config: AppConfig,
    *,
    s3_client=None
) -> dict:
    """Persist a report using validated S3 responses."""

    def unknown_response():
        return {
            "backend": "s3",
            "status": "outcome_unknown",
            "location": None,
            "error": {
                "code": "InvalidStorageResponse",
                "message": "Cloud report persistence could not be verified."
            }
        }

    if s3_client is None:
        return {
            "backend": "s3",
            "status": "rejected",
            "location": None,
            "error": {
                "code": "S3ClientRequired",
                "message": "A configured S3 client is required."
            }
        }

    try:
        upload = upload_report_safely(
            s3_client,
            config.report_bucket,
            result
        )
    except Exception:
        return unknown_response()

    if not isinstance(upload, dict):
        return unknown_response()

    success = upload.get("success")
    status = upload.get("status")
    data = upload.get("data")
    error = upload.get("error")

    if type(success) is not bool:
        return unknown_response()

    if success:

        if (
            status != "uploaded"
            or error is not None
            or not isinstance(data, dict)
        ):
            return unknown_response()

        from app.s3_storage import (
            build_report_key,
            validate_bucket_name
        )

        try:
            bucket = validate_bucket_name(
                config.report_bucket
            )
            key = build_report_key(
                result.get("incident_id")
            )
        except ValueError:
            return unknown_response()

        expected_uri = f"s3://{bucket}/{key}"

        if data.get("uri") != expected_uri:
            return unknown_response()

        return {
            "backend": "s3",
            "status": "saved",
            "location": expected_uri,
            "error": None
        }

    if (
        status not in (
            "duplicate",
            "rejected",
            "failed",
            "outcome_unknown"
        )
        or data is not None
        or not isinstance(error, dict)
        or not isinstance(error.get("code"), str)
        or not error["code"].strip()
    ):
        return unknown_response()

    from app.evidence_security import redact_sensitive_text

    safe_error = {
        key: redact_sensitive_text(value)
        if isinstance(value, str) else value
        for key, value in error.items()
        if key in (
            "code",
            "category",
            "message",
            "recommendation",
            "retryable"
        )
        and type(value) in (str, bool)
    }

    return {
        "backend": "s3",
        "status": status,
        "location": None,
        "error": safe_error
    }


def persist_incident_report(
    result: dict,
    config: AppConfig,
    *,
    s3_client=None
) -> dict:
    """Route report persistence according to execution mode."""

    if not isinstance(config, AppConfig):
        raise ValueError("Invalid application configuration.")

    if not isinstance(result, dict):
        raise ValueError("Invalid investigation result.")

    backend = {
        "local": "local",
        "hybrid": "s3"
    }.get(config.mode)

    if backend is None:
        raise ValueError("Unsupported storage mode.")

    if result.get("mode") != config.mode:
        raise ValueError("Investigation mode mismatch.")

    if result.get("status") == "failed":
        return {
            "backend": backend,
            "status": "skipped",
            "location": None,
            "error": None
        }

    if config.mode == "local":
        return persist_local_report(result)

    return persist_cloud_report(
        result,
        config,
        s3_client=s3_client
    )
