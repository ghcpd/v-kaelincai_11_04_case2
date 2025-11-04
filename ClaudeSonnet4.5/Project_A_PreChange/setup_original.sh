#!/bin/bash
# Setup script for Project_A_PreChange

echo "Setting up Project_A_PreChange environment..."

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements_original.txt

echo "Setup complete for Project_A_PreChange"
