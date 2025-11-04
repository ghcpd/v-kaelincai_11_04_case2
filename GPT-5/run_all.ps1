$ErrorActionPreference = 'Stop'
Push-Location Project_A_PreChange
bash run_tests.sh
Pop-Location
Push-Location Project_B_PostChange
bash run_tests.sh
Pop-Location
python generate_compare_report.py
