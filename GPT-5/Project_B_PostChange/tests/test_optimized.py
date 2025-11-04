import json, time, os, statistics
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / 'test_data.json'
SRC = Path(__file__).resolve().parents[1].parent / 'src'
sys.path.append(str(SRC))
from analyze_ui import analyze  # type: ignore

RESULTS_DIR = Path(__file__).resolve().parents[1].parent / 'results'
LOG_DIR = Path(__file__).resolve().parents[1].parent / 'logs'
PERF_DIR = Path(__file__).resolve().parents[1].parent / 'performance'
RESULTS_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
PERF_DIR.mkdir(exist_ok=True)

MANDATORY_PATCH_TYPES = {"missing_alt","low_contrast","unclear_cta","button_order","malformed_input","malformed_child"}

log_lines = []
case_results = []
latencies = []

with open(DATA_FILE,'r',encoding='utf-8') as f:
    data = json.load(f)

for case in data['cases']:
    cid = case['id']
    ui_json = case['input']['ui_json']
    expected = case['expected']
    start = time.time()
    suggestions = analyze(ui_json)
    elapsed_ms = (time.time() - start)*1000.0
    latencies.append(elapsed_ms)

    expected_set = {(e['issue_type'], e['location']) for e in expected}
    found_map = {(s['issue_type'], s['location']): s for s in suggestions}
    matched = expected_set & set(found_map.keys())
    detection_accuracy = len(matched)/len(expected_set) if expected_set else 1.0

    # Patch compliance
    patch_compliance = 0
    needed = 0
    for etype, loc in expected_set:
        if etype in MANDATORY_PATCH_TYPES:
            needed += 1
            s = found_map.get((etype, loc))
            if s and s.get('patch'):
                patch_compliance += 1
    patch_rate = patch_compliance / needed if needed else 1.0

    false_positive = [s for s in suggestions if (s['issue_type'], s['location']) not in expected_set]
    false_positive_rate = len(false_positive)/max(len(suggestions),1)
    avg_conf = sum(s.get('confidence',0) for s in suggestions)/max(len(suggestions),1)

    status = 'pass' if detection_accuracy == 1.0 and patch_rate == 1.0 else 'fail'
    case_results.append({
        'case_id': cid,
        'detection_accuracy': detection_accuracy,
        'patch_rate': patch_rate,
        'false_positive_rate': false_positive_rate,
        'avg_confidence': avg_conf,
        'latency_ms': elapsed_ms,
        'expected': expected,
        'suggestions': suggestions,
        'status': status
    })
    log_lines.append(f"{cid}: accuracy={detection_accuracy:.2f} patch_rate={patch_rate:.2f} fp_rate={false_positive_rate:.2f} latency={elapsed_ms:.1f}ms status={status}")

summary = {
    'overall_detection_accuracy': sum(cr['detection_accuracy'] for cr in case_results)/len(case_results),
    'overall_patch_rate': sum(cr['patch_rate'] for cr in case_results)/len(case_results),
    'avg_false_positive_rate': sum(cr['false_positive_rate'] for cr in case_results)/len(case_results),
    'avg_latency_ms': sum(cr['latency_ms'] for cr in case_results)/len(case_results),
    'median_latency_ms': statistics.median(cr['latency_ms'] for cr in case_results),
    'avg_confidence': sum(cr['avg_confidence'] for cr in case_results)/len(case_results),
    'cases': case_results
}

with open(RESULTS_DIR/'results_optimized.json','w',encoding='utf-8') as f:
    json.dump(summary,f,indent=2)
with open(LOG_DIR/'log_optimized.txt','w',encoding='utf-8') as f:
    f.write('\n'.join(log_lines))
with open(PERF_DIR/'time_optimized.txt','w',encoding='utf-8') as f:
    f.write(f"avg_latency_ms={summary['avg_latency_ms']:.2f}\nmedian_latency_ms={summary['median_latency_ms']:.2f}\n")

print(json.dumps(summary, indent=2))
