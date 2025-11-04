# PowerShell script to run tests for Project_B_PostChange

Write-Host "Running tests for Project_B_PostChange..."

# Create directories
New-Item -ItemType Directory -Force -Path logs, results, performance | Out-Null

# Run tests
python tests/test_optimized.py > logs/log_optimized.txt 2>&1

Write-Host "Tests complete. Results saved to results/results_optimized.json"
