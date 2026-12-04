#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -x ".venv/bin/python" ]; then
    echo "Project virtual environment is missing."
    exit 1
fi

export OPSPILOT_MODE="${OPSPILOT_MODE:-local}"

umask 077

exec .venv/bin/python -m streamlit run dashboard.py \
    --server.address=127.0.0.1 \
    --server.enableCORS=true \
    --server.enableXsrfProtection=true
