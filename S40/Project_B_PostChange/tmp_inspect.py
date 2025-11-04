import json
import pathlib
from src.analyze_ui import analyze_ui

root = pathlib.Path(__file__).resolve().parent
with open(root.parent / "test_data.json", "r", encoding="utf-8") as handle:
    data = json.load(handle)

for case_id in ("missing_alt_text", "hidden_overlay", "deep_nested_focus"):
    case = next(case for case in data["cases"] if case["id"] == case_id)
    result = analyze_ui(case["input"], project_root=str(root))
    print(case_id)
    for suggestion in result["suggestions"]:
        print("  ", suggestion)
