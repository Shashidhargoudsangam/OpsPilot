#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -x ".venv/bin/python" ]; then
    echo "Project virtual environment is missing."
    exit 1
fi

export OPSPILOT_MODE="${OPSPILOT_MODE:-local}"

exec .venv/bin/python -m streamlit run dashboard.py
