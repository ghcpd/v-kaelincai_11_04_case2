# PowerShell script to run all tests and generate comparison report

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Running UI/UX Analyzer Test Suite" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Run Project A (Original)
Write-Host "Running Project_A_PreChange tests..." -ForegroundColor Yellow
Push-Location Project_A_PreChange
& .\run_tests.ps1
Pop-Location
Write-Host ""

# Run Project B (Optimized)
Write-Host "Running Project_B_PostChange tests..." -ForegroundColor Yellow
Push-Location Project_B_PostChange
& .\run_tests.ps1
Pop-Location
Write-Host ""

# Generate comparison report
Write-Host "Generating comparison report..." -ForegroundColor Yellow
python generate_compare_report.py
Write-Host ""

Write-Host "======================================" -ForegroundColor Green
Write-Host "All tests complete!" -ForegroundColor Green
Write-Host "See compare_report.md for results" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
