$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

& "$Root\Project_A_PreChange\run_tests.ps1"
& "$Root\Project_B_PostChange\run_tests.ps1"

python "$Root\generate_compare_report.py" `
    --baseline "$Root\Project_A_PreChange\results\results_original.json" `
    --optimized "$Root\Project_B_PostChange\results\results_optimized.json" `
    --output "$Root\compare_report.md"
