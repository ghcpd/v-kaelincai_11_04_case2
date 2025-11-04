#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
source .venv/bin/activate
pip install -r requirements_original.txt
printf "Setup complete for baseline.\n"
