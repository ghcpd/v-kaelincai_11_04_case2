Param()

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ProjectDir '.venv_original'
$PythonExe = 'python'

if (-not (Test-Path $VenvDir)) {
    & $PythonExe -m venv $VenvDir
}

$ActivateScript = Join-Path $VenvDir 'Scripts\Activate.ps1'
. $ActivateScript

& python -m pip install --upgrade pip | Out-Null
& python -m pip install -r (Join-Path $ProjectDir 'requirements_original.txt') | Out-Null

& python (Join-Path $ProjectDir 'tests\test_original.py')
