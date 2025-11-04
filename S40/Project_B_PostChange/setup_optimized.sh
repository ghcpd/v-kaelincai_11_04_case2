#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements_optimized.txt
python - <<'PY'
from pathlib import Path
from tests.utils import ensure_sample_images
ensure_sample_images(Path(__file__).resolve().parent / 'data')
print('Generated gradient samples.')
PY
