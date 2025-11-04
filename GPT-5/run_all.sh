#!/usr/bin/env bash
set -euo pipefail
( cd Project_A_PreChange && bash run_tests.sh )
( cd Project_B_PostChange && bash run_tests.sh )
python generate_compare_report.py
