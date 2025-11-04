Param()
$ErrorActionPreference = 'Stop'
$venvPath = Join-Path $PSScriptRoot '.venv'
if (-not (Test-Path $venvPath)) {
    python -m venv $venvPath
}
$env:VIRTUAL_ENV = $venvPath
$pythonBin = Join-Path $venvPath 'Scripts/python.exe'
& $pythonBin -m pip install --upgrade pip | Out-Null
& $pythonBin -m pip install -r (Join-Path $PSScriptRoot 'requirements_optimized.txt') | Out-Null
& $pythonBin -m pytest (Join-Path $PSScriptRoot 'tests/test_optimized.py') -q
