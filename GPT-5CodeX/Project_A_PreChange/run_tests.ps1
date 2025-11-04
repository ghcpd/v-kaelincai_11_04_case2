Param(
    [string]$ResultsFile = "results/results_original.json",
    [string]$LogFile = "logs/log_original.txt",
    [string]$LatencyFile = "performance/time_original.txt"
)

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ProjectDir ".venv_original"

if (-not (Test-Path $VenvDir)) {
    python -m venv $VenvDir
}

$ActivateScript = Join-Path $VenvDir "Scripts/Activate.ps1"
. $ActivateScript

python -m pip install --upgrade pip | Out-Null
python -m pip install -r (Join-Path $ProjectDir "requirements_original.txt") | Out-Null
python (Join-Path $ProjectDir "data/create_sample_images.py")

python -m tests.test_original `
    --results-file (Join-Path $ProjectDir $ResultsFile) `
    --log-file (Join-Path $ProjectDir $LogFile) `
    --latency-file (Join-Path $ProjectDir $LatencyFile)

Deactivate
