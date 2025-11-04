# PowerShell script to run tests for Project_A_PreChange

Write-Host "Running tests for Project_A_PreChange..."

# Create directories
New-Item -ItemType Directory -Force -Path logs, results, performance | Out-Null

# Run tests
python tests/test_original.py > logs/log_original.txt 2>&1

Write-Host "Tests complete. Results saved to results/results_original.json"
