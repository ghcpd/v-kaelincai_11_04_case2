#!/bin/bash
# Run tests for Project_B_PostChange

echo "Running tests for Project_B_PostChange..."

# Create directories
mkdir -p logs results performance

# Run tests
python tests/test_optimized.py > logs/log_optimized.txt 2>&1

echo "Tests complete. Results saved to results/results_optimized.json"
