#!/bin/bash
# Setup script for Project_B_PostChange

echo "Setting up Project_B_PostChange environment..."

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements_optimized.txt

echo "Setup complete for Project_B_PostChange"
