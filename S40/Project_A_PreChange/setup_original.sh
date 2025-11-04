#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements_original.txt
python - <<'PY'
from tests.utils import ensure_sample_images
from pathlib import Path
ensure_sample_images(Path(__file__).resolve().parent / 'data')
print('Sample images ensured.')
PY
