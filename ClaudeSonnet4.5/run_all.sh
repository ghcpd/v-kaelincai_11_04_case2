#!/bin/bash
# Master script to run all tests and generate comparison report

echo "======================================"
echo "Running UI/UX Analyzer Test Suite"
echo "======================================"
echo ""

# Run Project A (Original)
echo "Running Project_A_PreChange tests..."
cd Project_A_PreChange
bash run_tests.sh
cd ..
echo ""

# Run Project B (Optimized)
echo "Running Project_B_PostChange tests..."
cd Project_B_PostChange
bash run_tests.sh
cd ..
echo ""

# Generate comparison report
echo "Generating comparison report..."
python generate_compare_report.py
echo ""

echo "======================================"
echo "All tests complete!"
echo "See compare_report.md for results"
echo "======================================"
