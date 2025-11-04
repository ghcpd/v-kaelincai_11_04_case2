"""
Baseline UI/UX Analyzer - Basic heuristic rules
"""
import json
import time
from typing import Dict, List, Any


class UIAnalyzer:
    def __init__(self):
        self.issues = []
        
    def analyze(self, ui_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze UI data and return suggestions"""
        self.issues = []
        start_time = time.time()
        
        try:
            if isinstance(ui_data, dict):
                if 'components' in ui_data:
                    self._analyze_components(ui_data['components'])
                elif 'type' in ui_data:
                    self._analyze_component(ui_data, "root")
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                'suggestions': self.issues,
                'processing_time_ms': processing_time,
                'total_issues': len(self.issues)
            }
        except Exception as e:
            return {
                'suggestions': [],
                'processing_time_ms': 0,
                'error': str(e)
            }
    
    def _analyze_components(self, components: List[Dict], path: str = ""):
        """Recursively analyze components"""
        for idx, component in enumerate(components):
            component_path = f"{path}.{idx}" if path else str(idx)
            self._analyze_component(component, component_path)
            
            if 'children' in component and isinstance(component['children'], list):
                self._analyze_components(component['children'], component_path)
    
    def _analyze_component(self, component: Dict, path: str):
        """Analyze single component"""
        comp_type = component.get('type', '')
        
        # Check for missing alt text on images
        if comp_type == 'image':
            if not component.get('alt') or component.get('alt', '').strip() == '':
                self.issues.append({
                    'issue_type': 'missing_alt_text',
                    'severity': 'high',
                    'location': path,
                    'component_id': component.get('id', 'unknown'),
                    'suggested_fix': 'Add descriptive alt text for screen readers',
                    'confidence': 0.9
                })
        
        # Check for buttons without labels
        if comp_type == 'button':
            if not component.get('label') or component.get('label', '').strip() == '':
                self.issues.append({
                    'issue_type': 'missing_button_label',
                    'severity': 'high',
                    'location': path,
                    'component_id': component.get('id', 'unknown'),
                    'suggested_fix': 'Add descriptive label to button',
                    'confidence': 0.85
                })
        
        # Basic contrast check (simplified)
        if 'color' in component and 'background' in component:
            # Simplified check - just flag if colors look similar
            color = component.get('color', '')
            bg = component.get('background', '')
            if color and bg and color.lower() == bg.lower():
                self.issues.append({
                    'issue_type': 'low_contrast',
                    'severity': 'medium',
                    'location': path,
                    'component_id': component.get('id', 'unknown'),
                    'suggested_fix': 'Increase color contrast for better readability',
                    'confidence': 0.7
                })


def analyze_ui_json(input_file: str, output_file: str = None) -> Dict:
    """Main entry point for analysis"""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            ui_data = json.load(f)
        
        analyzer = UIAnalyzer()
        results = analyzer.analyze(ui_data)
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2)
        
        return results
    except Exception as e:
        return {'error': str(e), 'suggestions': [], 'processing_time_ms': 0}


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        result = analyze_ui_json(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
        print(json.dumps(result, indent=2))
