Param(
    [string]$ResultsFile = "results/results_optimized.json",
    [string]$LogFile = "logs/log_optimized.txt",
    [string]$LatencyFile = "performance/time_optimized.txt"
)

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ProjectDir ".venv_optimized"

if (-not (Test-Path $VenvDir)) {
    python -m venv $VenvDir
}

$ActivateScript = Join-Path $VenvDir "Scripts/Activate.ps1"
. $ActivateScript

python -m pip install --upgrade pip | Out-Null
python -m pip install -r (Join-Path $ProjectDir "requirements_optimized.txt") | Out-Null
python (Join-Path $ProjectDir "data/create_sample_images.py")

python -m tests.test_optimized `
    --results-file (Join-Path $ProjectDir $ResultsFile) `
    --log-file (Join-Path $ProjectDir $LogFile) `
    --latency-file (Join-Path $ProjectDir $LatencyFile)

Deactivate
