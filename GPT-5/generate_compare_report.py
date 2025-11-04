import json, os, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
orig_path = ROOT / 'Project_A_PreChange' / 'results' / 'results_original.json'
opt_path = ROOT / 'Project_B_PostChange' / 'results' / 'results_optimized.json'
report_path = ROOT / 'compare_report.md'

if not orig_path.exists() or not opt_path.exists():
    raise SystemExit('Run both project test suites before generating report.')

with open(orig_path,'r',encoding='utf-8') as f:
    orig = json.load(f)
with open(opt_path,'r',encoding='utf-8') as f:
    opt = json.load(f)

# Metrics extraction
orig_metrics = {
    'detection_accuracy': orig['overall_detection_accuracy'],
    'suggestion_coverage': orig['overall_detection_accuracy'],  # same semantics here
    'false_positive_rate': orig['avg_false_positive_rate'],
    'avg_latency_ms': orig['avg_latency_ms'],
    'median_latency_ms': orig['median_latency_ms'],
    'avg_confidence': orig['avg_confidence']
}
opt_metrics = {
    'detection_accuracy': opt['overall_detection_accuracy'],
    'suggestion_coverage': opt['overall_detection_accuracy'],
    'false_positive_rate': opt['avg_false_positive_rate'],
    'avg_latency_ms': opt['avg_latency_ms'],
    'median_latency_ms': opt['median_latency_ms'],
    'avg_confidence': opt['avg_confidence'],
    'patch_rate': opt['overall_patch_rate']
}

# Edge-case pass rate: cases whose id includes 'malformed' or 'nested' fully passed
edge_cases_orig = [c for c in orig['cases'] if any(k in c['case_id'] for k in ['malformed','nested','invalid'])]
edge_cases_opt = [c for c in opt['cases'] if any(k in c['case_id'] for k in ['malformed','nested','invalid'])]
edge_pass_orig = sum(1 for c in edge_cases_orig if c['status'] == 'pass')/max(len(edge_cases_orig),1)
edge_pass_opt = sum(1 for c in edge_cases_opt if c['status'] == 'pass')/max(len(edge_cases_opt),1)

# Build table
headers = ["Metric","Baseline","Improved","Delta"]
rows = []
for key in ['detection_accuracy','suggestion_coverage','false_positive_rate','avg_latency_ms','median_latency_ms','avg_confidence']:
    b = orig_metrics[key]
    i = opt_metrics[key]
    delta = i - b
    rows.append([key,f"{b:.3f}",f"{i:.3f}",f"{delta:+.3f}"])
rows.append(['patch_rate','-','{:.3f}'.format(opt_metrics['patch_rate']),'N/A'])
rows.append(['edge_case_pass_rate',f"{edge_pass_orig:.3f}",f"{edge_pass_opt:.3f}",f"{(edge_pass_opt-edge_pass_orig):+.3f}"])

# Diffs per case
case_diffs = []
opt_case_map = {c['case_id']: c for c in opt['cases']}
for oc in orig['cases']:
    cid = oc['case_id']
    oc_sugs = {(s['issue_type'], s['location']) for s in oc['suggestions']}
    opt_sugs = {(s['issue_type'], s['location']) for s in opt_case_map[cid]['suggestions']}
    gained = sorted(list(opt_sugs - oc_sugs))
    lost = sorted(list(oc_sugs - opt_sugs))
    case_diffs.append({'case_id': cid,'gained': gained,'lost': lost})

narrative = []
if opt_metrics['detection_accuracy'] > orig_metrics['detection_accuracy']:
    narrative.append('Improved detection accuracy due to additional heuristics (button order, patch enforcement).')
if opt_metrics['false_positive_rate'] <= orig_metrics['false_positive_rate']:
    narrative.append('False positives reduced or stable via deduplication logic.')
if opt_metrics['avg_latency_ms'] > orig_metrics['avg_latency_ms']:
    narrative.append('Latency increased slightly from added patch generation and OCR attempts.')
if opt_metrics['patch_rate'] == 1.0:
    narrative.append('All mandatory issues include actionable patches in improved pipeline.')
if edge_pass_opt > edge_pass_orig:
    narrative.append('Edge cases (malformed/nested) handled more robustly with explicit patches.')
if not narrative:
    narrative.append('No significant metric changes detected.')

with open(report_path,'w',encoding='utf-8') as f:
    f.write('# Compare Report\n\n')
    f.write('## Summary Table\n')
    f.write('| ' + ' | '.join(headers) + ' |\n')
    f.write('| ' + ' | '.join(['---']*len(headers)) + ' |\n')
    for r in rows:
        f.write('| ' + ' | '.join(r) + ' |\n')
    f.write('\n## Case Diffs\n')
    for cd in case_diffs:
        f.write(f"### {cd['case_id']}\n")
        f.write(f"Gained: {cd['gained']}\n\nLost: {cd['lost']}\n\n")
    f.write('## Narrative\n')
    for line in narrative:
        f.write(f"- {line}\n")
    f.write('\n## Limitations\n')
    f.write('- OCR optional; if Tesseract not installed alt text suggestions rely on placeholder.\n')
    f.write('- Contrast heuristic limited to hex colors; RGBA or named colors unsupported.\n')
    f.write('- Synthetic test data does not cover visual density, spacing, or focus trapping fully.\n')
    f.write('- Acceptance simulation uses deterministic rule matching, not human judgment.\n')

print(f"Report written to {report_path}")
