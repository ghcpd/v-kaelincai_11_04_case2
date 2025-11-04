$ErrorActionPreference = 'Stop'
if (!(Test-Path .venv)) { python -m venv .venv }
. .venv/Scripts/Activate.ps1
pip install -r requirements_original.txt
python tests/test_original.py | Out-File -FilePath logs/log_original_console.txt -Encoding utf8
