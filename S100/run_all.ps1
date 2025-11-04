Param()

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Push-Location (Join-Path $Root 'Project_A_PreChange')
./run_tests.ps1
Pop-Location

Push-Location (Join-Path $Root 'Project_B_PostChange')
./run_tests.ps1
Pop-Location

python (Join-Path $Root 'generate_compare_report.py')
Write-Host "Comparison report written to" (Join-Path $Root 'compare_report.md')
