# UI/UX Improvement Analyzer - Evaluation Framework

## Overview

This project evaluates AI models' ability to perform UI/UX improvement tasks including detecting accessibility issues, proposing layout improvements, and generating actionable suggestions. The framework provides automated testing with before/after comparison.

## Project Structure

```
chatWorkspace/
├── Project_A_PreChange/          # Baseline analyzer
│   ├── src/
│   │   └── analyze_ui.py         # Basic heuristic analyzer
│   ├── tests/
│   │   └── test_original.py      # Test suite
│   ├── results/
│   │   └── results_original.json
│   ├── performance/
│   │   └── time_original.txt
│   ├── logs/
│   │   └── log_original.txt
│   ├── requirements_original.txt
│   ├── setup_original.sh
│   ├── run_tests.sh
│   └── run_tests.ps1
│
├── Project_B_PostChange/         # Improved analyzer
│   ├── src/
│   │   └── analyze_ui.py         # Enhanced analyzer with WCAG compliance
│   ├── tests/
│   │   └── test_optimized.py     # Test suite
│   ├── results/
│   │   └── results_optimized.json
│   ├── performance/
│   │   └── time_optimized.txt
│   ├── logs/
│   │   └── log_optimized.txt
│   ├── requirements_optimized.txt
│   ├── setup_optimized.sh
│   ├── run_tests.sh
│   └── run_tests.ps1
│
├── test_data.json                # Master test cases
├── generate_compare_report.py    # Report generator
├── compare_report.md             # Generated comparison
├── run_all.sh                    # Master test runner (Linux/Mac)
├── run_all.ps1                   # Master test runner (Windows)
└── README.md                     # This file
```

## Test Scenarios

The framework tests 7 comprehensive scenarios:

1. **TC001**: Missing alt text on images (normal case)
2. **TC002**: Low contrast text (normal case)
3. **TC003**: Button without label (normal case)
4. **TC004**: Deeply nested component tree (edge case)
5. **TC005**: Malformed input handling (edge case)
6. **TC006**: Multiple form inputs without labels (normal case)
7. **TC007**: Complex case with multiple issue types (boundary case)

## Quick Start

### Windows (PowerShell)

```powershell
# Run all tests and generate report
.\run_all.ps1

# Or run individual projects
cd Project_A_PreChange
.\run_tests.ps1
cd ..\Project_B_PostChange
.\run_tests.ps1
cd ..
python generate_compare_report.py
```

### Linux/Mac

```bash
# Run all tests and generate report
bash run_all.sh

# Or run individual projects
cd Project_A_PreChange
bash run_tests.sh
cd ../Project_B_PostChange
bash run_tests.sh
cd ..
python generate_compare_report.py
```

## Test Data Format

Test cases are defined in `test_data.json`:

```json
{
  "id": "TC001",
  "description": "Image missing alt text",
  "category": "normal",
  "input": {
    "type": "image",
    "id": "hero-image",
    "src": "/images/hero.png",
    "alt": ""
  },
  "expected_output": {
    "suggestions": [
      {
        "issue_type": "missing_alt_text",
        "severity": "high",
        "component_id": "hero-image",
        "suggested_fix": "Add descriptive alt text",
        "confidence": 0.9
      }
    ]
  },
  "expected_status": "pass"
}
```

## Evaluation Metrics

The framework measures:

- **Detection Accuracy**: Ratio of detected to expected issues
- **Suggestion Coverage**: Percentage of expected issues matched
- **False Positive Rate**: Ratio of incorrect detections
- **Processing Time**: Average latency per test case
- **Edge Case Pass Rate**: Success rate on complex inputs

## Key Improvements in Optimized Version

### Enhanced Detection
- WCAG 2.1 compliant contrast ratio calculation
- Detection of insufficient alt text (too short)
- Identification of unclear button labels
- Form input label validation
- Keyboard navigation issue detection

### Better Output
- Actionable patch suggestions
- Confidence scores
- Structured fix recommendations
- Deduplication of repeated issues

### Algorithm Enhancements
- Proper relative luminance calculation
- Size-based contrast thresholds (4.5:1 for normal, 3:1 for large text)
- Robust error handling
- Type-safe component traversal

## Extending the Framework

### Adding New Test Cases

Edit `test_data.json`:

```json
{
  "id": "TC008",
  "description": "Your test description",
  "category": "normal|edge|boundary",
  "input": { /* UI component structure */ },
  "expected_output": {
    "suggestions": [ /* expected issues */ ]
  },
  "expected_status": "pass|fail"
}
```

### Adding New Detection Rules

Edit `Project_B_PostChange/src/analyze_ui.py`:

```python
def _analyze_component(self, component: Dict, path: str):
    # Add new rule
    if component.get('type') == 'your-type':
        if condition:
            self.issues.append({
                'issue_type': 'your_issue_type',
                'severity': 'high|medium|low',
                'location': path,
                'component_id': component.get('id'),
                'suggested_fix': 'Description',
                'patch': {'field': 'value'},
                'confidence': 0.9
            })
```

## Limitations

- **Synthetic evaluation**: Uses JSON UI descriptions, not real screenshots
- **Heuristic-based**: Rule-based detection, not ML models
- **No visual context**: Cannot analyze actual rendered appearance
- **Limited scope**: Focuses on accessibility, not overall UX quality
- **English-only**: No localization support

## Future Enhancements

1. **Screenshot Analysis**: OCR and computer vision integration
2. **ML Models**: Train on labeled accessibility datasets
3. **Framework Parsers**: React, Vue, Angular component support
4. **Human Feedback**: Validation loop for suggestion quality
5. **Internationalization**: Multi-language support
6. **Integration Testing**: Real application testing

## Requirements

- Python 3.7+
- No external dependencies required for basic functionality
- Optional: PIL/Pillow for future image processing

## License

This is an evaluation framework for AI model testing purposes.

## Support

For questions or issues, refer to the test logs in `Project_A_PreChange/logs/` and `Project_B_PostChange/logs/`.
