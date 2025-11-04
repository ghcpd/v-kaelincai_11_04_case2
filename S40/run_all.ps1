Param()
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
Push-Location (Join-Path $root 'Project_A_PreChange')
try {
    ./run_tests.ps1
} finally {
    Pop-Location
}
Push-Location (Join-Path $root 'Project_B_PostChange')
try {
    ./run_tests.ps1
} finally {
    Pop-Location
}
python (Join-Path $root 'generate_compare_report.py')
