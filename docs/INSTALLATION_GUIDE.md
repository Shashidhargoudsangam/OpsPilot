# Installation Guide

## Requirements

- Python 3.12
- Git
- Ollama
- Sufficient memory and disk space for local models

## Setup

    git clone https://github.com/Shashidhargoudsangam/OpsPilot.git
    cd OpsPilot
    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip check

## AI Models

    ollama pull llama3.2:3b
    ollama pull qwen3:latest
    ollama list

Start Ollama if it is not already running.

## Launch

    OPSPILOT_MODE=local OPSPILOT_ROUTING_MODE=fast bash scripts/start_opspilot.sh

Open http://127.0.0.1:8501.

## Health Check

    curl --noproxy '*' -fsS http://127.0.0.1:8501/_stcore/health

Expected response: ok.

## Troubleshooting

- Missing model: verify ollama list.
- Ollama unavailable: start the local service.
- Port occupied: identify the listener before stopping it.
- Invalid incident: provide valid input values.
- Duplicate report: choose a new incident identifier.

Development and live verification used macOS on Apple Silicon.
Other platforms require independent verification.
