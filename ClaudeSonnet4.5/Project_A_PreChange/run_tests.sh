#!/bin/bash
# Run tests for Project_A_PreChange

echo "Running tests for Project_A_PreChange..."

# Create directories
mkdir -p logs results performance

# Run tests
python tests/test_original.py > logs/log_original.txt 2>&1

echo "Tests complete. Results saved to results/results_original.json"
