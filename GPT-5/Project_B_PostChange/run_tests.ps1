$ErrorActionPreference = 'Stop'
if (!(Test-Path .venv)) { python -m venv .venv }
. .venv/Scripts/Activate.ps1
pip install -r requirements_optimized.txt
python tests/test_optimized.py | Out-File -FilePath logs/log_optimized_console.txt -Encoding utf8
