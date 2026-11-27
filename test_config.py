"""Automated tests for OpsPilot environment configuration."""

import os
from dataclasses import FrozenInstanceError
from unittest.mock import patch

import pytest

from app.config import load_config


HYBRID_ENV = {
    "OPSPILOT_MODE": "hybrid",
    "AWS_REGION": "ap-southeast-2",
    "OPSPILOT_LOG_GROUP": "/opspilot/payment-service",
    "OPSPILOT_REPORT_BUCKET": "opspilot-test-reports",
}


def test_default_configuration():

    with patch.dict(os.environ, {}, clear=True):
        config = load_config()

    assert config.mode == "local"
    assert config.aws_region == "ap-southeast-2"
    assert config.log_group == ""
    assert config.report_bucket == ""
    assert config.routing_mode == "legacy"
    assert config.log_lookback_minutes == 60
    assert config.max_log_events == 100


def test_valid_hybrid_configuration():

    environment = {
        **HYBRID_ENV,
        "OPSPILOT_ROUTING_MODE": "auto",
        "OPSPILOT_LOG_LOOKBACK_MINUTES": "30",
        "OPSPILOT_MAX_LOG_EVENTS": "200",
    }

    with patch.dict(os.environ, environment, clear=True):
        config = load_config()

    assert config.mode == "hybrid"
    assert config.aws_region == "ap-southeast-2"
    assert config.log_group == "/opspilot/payment-service"
    assert config.report_bucket == "opspilot-test-reports"
    assert config.routing_mode == "auto"
    assert config.log_lookback_minutes == 30
    assert config.max_log_events == 200


def test_configuration_normalization():

    environment = {
        **HYBRID_ENV,
        "OPSPILOT_MODE": " HYBRID ",
        "OPSPILOT_ROUTING_MODE": " AUTO ",
        "AWS_REGION": " ap-southeast-2 ",
        "OPSPILOT_LOG_GROUP": " /opspilot/payment-service ",
        "OPSPILOT_REPORT_BUCKET": " opspilot-test-reports ",
    }

    with patch.dict(os.environ, environment, clear=True):
        config = load_config()

    assert config.mode == "hybrid"
    assert config.routing_mode == "auto"
    assert config.aws_region == "ap-southeast-2"
    assert config.log_group == "/opspilot/payment-service"
    assert config.report_bucket == "opspilot-test-reports"


def test_environment_isolation():

    with patch.dict(os.environ, {}, clear=True):

        assert load_config().mode == "local"

        with patch.dict(os.environ, HYBRID_ENV):
            assert load_config().mode == "hybrid"

        assert load_config().mode == "local"
        assert load_config().routing_mode == "legacy"


@pytest.mark.parametrize(
    "environment, expected",
    [
        (
            {"OPSPILOT_MODE": "production"},
            "Unsupported OpsPilot execution mode."
        ),
        (
            {"OPSPILOT_ROUTING_MODE": "turbo"},
            "Unsupported AI routing mode."
        ),
        (
            {"OPSPILOT_LOG_LOOKBACK_MINUTES": "abc"},
            "Log limits must be valid integers."
        ),
        (
            {"OPSPILOT_MAX_LOG_EVENTS": "abc"},
            "Log limits must be valid integers."
        ),
        (
            {"OPSPILOT_LOG_LOOKBACK_MINUTES": "0"},
            "Log lookback must be between 1 and 1440 minutes."
        ),
        (
            {"OPSPILOT_LOG_LOOKBACK_MINUTES": "-10"},
            "Log lookback must be between 1 and 1440 minutes."
        ),
        (
            {"OPSPILOT_LOG_LOOKBACK_MINUTES": "1441"},
            "Log lookback must be between 1 and 1440 minutes."
        ),
        (
            {"OPSPILOT_MAX_LOG_EVENTS": "0"},
            "Maximum log events must be between 1 and 1000."
        ),
        (
            {"OPSPILOT_MAX_LOG_EVENTS": "-100"},
            "Maximum log events must be between 1 and 1000."
        ),
        (
            {"OPSPILOT_MAX_LOG_EVENTS": "1001"},
            "Maximum log events must be between 1 and 1000."
        ),
        (
            {**HYBRID_ENV, "AWS_REGION": ""},
            "AWS region is required in hybrid mode."
        ),
        (
            {**HYBRID_ENV, "OPSPILOT_LOG_GROUP": ""},
            "CloudWatch log group is required in hybrid mode."
        ),
        (
            {**HYBRID_ENV, "OPSPILOT_REPORT_BUCKET": ""},
            "S3 report bucket is required in hybrid mode."
        ),
    ],
)
def test_invalid_configuration(environment, expected):

    with patch.dict(os.environ, environment, clear=True):

        with pytest.raises(ValueError) as error:
            load_config()

        assert str(error.value) == expected


@pytest.mark.parametrize(
    "lookback, events",
    [
        (1, 100),
        (1440, 100),
        (60, 1),
        (60, 1000),
        (1, 1),
        (1440, 1000),
        (60, 100),
    ],
)
def test_configuration_boundaries(lookback, events):

    environment = {
        "OPSPILOT_LOG_LOOKBACK_MINUTES": str(lookback),
        "OPSPILOT_MAX_LOG_EVENTS": str(events),
    }

    with patch.dict(os.environ, environment, clear=True):
        config = load_config()

    assert config.log_lookback_minutes == lookback
    assert config.max_log_events == events


def test_configuration_immutability():

    with patch.dict(os.environ, {}, clear=True):
        config = load_config()

    with pytest.raises(FrozenInstanceError):
        config.mode = "hybrid"


@pytest.mark.parametrize(
    "mode",
    ["legacy", "auto", "fast", "deep"],
)
def test_supported_routing_modes(mode):

    with patch.dict(
        os.environ,
        {"OPSPILOT_ROUTING_MODE": mode},
        clear=True,
    ):
        config = load_config()

    assert config.routing_mode == mode
