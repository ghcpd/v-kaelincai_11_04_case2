"""
Test suite for baseline UI/UX analyzer
"""
import json
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from analyze_ui import UIAnalyzer


def load_test_data():
    """Load test data from root directory"""
    test_data_path = Path(__file__).parent.parent.parent / 'test_data.json'
    with open(test_data_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def fuzzy_match_suggestion(actual, expected):
    """Check if actual suggestion matches expected (allowing some flexibility)"""
    if actual['issue_type'] != expected['issue_type']:
        return False
    if actual['severity'] != expected['severity']:
        return False
    # Location and component_id should match
    if 'component_id' in expected and actual.get('component_id') != expected['component_id']:
        return False
    return True


def run_tests():
    """Run all test cases"""
    test_data = load_test_data()
    analyzer = UIAnalyzer()
    
    results = {
        'total_tests': len(test_data['test_cases']),
        'passed': 0,
        'failed': 0,
        'test_results': [],
        'metrics': {
            'total_issues_detected': 0,
            'total_expected_issues': 0,
            'detection_accuracy': 0.0,
            'avg_processing_time_ms': 0.0,
            'edge_case_pass_rate': 0.0
        }
    }
    
    total_time = 0
    edge_case_passed = 0
    edge_case_total = 0
    
    for test_case in test_data['test_cases']:
        test_id = test_case['id']
        input_data = test_case['input']
        expected_outputs = test_case['expected_output']['suggestions']
        expected_status = test_case['expected_status']
        
        # Run analysis
        result = analyzer.analyze(input_data)
        actual_suggestions = result.get('suggestions', [])
        total_time += result.get('processing_time_ms', 0)
        
        # Check if it's an edge case
        is_edge_case = 'edge' in test_case.get('category', '').lower()
        if is_edge_case:
            edge_case_total += 1
        
        # Compare results
        detected_count = len(actual_suggestions)
        expected_count = len(expected_outputs)
        
        results['metrics']['total_issues_detected'] += detected_count
        results['metrics']['total_expected_issues'] += expected_count
        
        # Match suggestions
        matched = 0
        for expected in expected_outputs:
            for actual in actual_suggestions:
                if fuzzy_match_suggestion(actual, expected):
                    matched += 1
                    break
        
        # Determine pass/fail
        passed = (matched == expected_count) and (expected_status == 'pass')
        
        if passed:
            results['passed'] += 1
            if is_edge_case:
                edge_case_passed += 1
        else:
            results['failed'] += 1
        
        results['test_results'].append({
            'test_id': test_id,
            'description': test_case['description'],
            'passed': passed,
            'expected_issues': expected_count,
            'detected_issues': detected_count,
            'matched_issues': matched,
            'processing_time_ms': result.get('processing_time_ms', 0)
        })
    
    # Calculate metrics
    if results['metrics']['total_expected_issues'] > 0:
        results['metrics']['detection_accuracy'] = (
            results['metrics']['total_issues_detected'] / 
            results['metrics']['total_expected_issues']
        )
    
    results['metrics']['avg_processing_time_ms'] = total_time / len(test_data['test_cases'])
    
    if edge_case_total > 0:
        results['metrics']['edge_case_pass_rate'] = edge_case_passed / edge_case_total
    
    # Save results
    output_dir = Path(__file__).parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / 'results_original.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    
    # Save time
    perf_dir = Path(__file__).parent.parent / 'performance'
    perf_dir.mkdir(exist_ok=True)
    with open(perf_dir / 'time_original.txt', 'w') as f:
        f.write(f"{results['metrics']['avg_processing_time_ms']:.2f}")
    
    print(f"Tests completed: {results['passed']}/{results['total_tests']} passed")
    print(f"Detection accuracy: {results['metrics']['detection_accuracy']:.2%}")
    print(f"Avg processing time: {results['metrics']['avg_processing_time_ms']:.2f} ms")
    
    return results


if __name__ == '__main__':
    results = run_tests()
    sys.exit(0 if results['failed'] == 0 else 1)
