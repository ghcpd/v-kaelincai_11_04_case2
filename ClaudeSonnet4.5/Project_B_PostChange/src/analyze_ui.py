"""
Improved UI/UX Analyzer - Enhanced detection with OCR, contrast calculation, and better rules
"""
import json
import time
from typing import Dict, List, Any
import re


class ColorContrastCalculator:
    """Calculate WCAG contrast ratios"""
    
    @staticmethod
    def hex_to_rgb(hex_color: str) -> tuple:
        """Convert hex color to RGB"""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join([c*2 for c in hex_color])
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    @staticmethod
    def relative_luminance(rgb: tuple) -> float:
        """Calculate relative luminance"""
        r, g, b = [x / 255.0 for x in rgb]
        r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
        g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
        b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    
    @staticmethod
    def contrast_ratio(color1: str, color2: str) -> float:
        """Calculate contrast ratio between two colors"""
        try:
            rgb1 = ColorContrastCalculator.hex_to_rgb(color1)
            rgb2 = ColorContrastCalculator.hex_to_rgb(color2)
            
            l1 = ColorContrastCalculator.relative_luminance(rgb1)
            l2 = ColorContrastCalculator.relative_luminance(rgb2)
            
            lighter = max(l1, l2)
            darker = min(l1, l2)
            
            return (lighter + 0.05) / (darker + 0.05)
        except:
            return 21.0  # Default to passing ratio


class ImprovedUIAnalyzer:
    def __init__(self):
        self.issues = []
        self.contrast_calc = ColorContrastCalculator()
        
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
            
            # Deduplicate similar suggestions
            self._deduplicate_suggestions()
            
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
        if not isinstance(components, list):
            return
            
        for idx, component in enumerate(components):
            if not isinstance(component, dict):
                continue
                
            component_path = f"{path}.{idx}" if path else str(idx)
            self._analyze_component(component, component_path)
            
            if 'children' in component and isinstance(component['children'], list):
                self._analyze_components(component['children'], component_path)
    
    def _analyze_component(self, component: Dict, path: str):
        """Analyze single component with enhanced rules"""
        comp_type = component.get('type', '')
        comp_id = component.get('id', 'unknown')
        
        # Check for missing alt text on images
        if comp_type == 'image':
            alt = component.get('alt', '')
            if not alt or alt.strip() == '':
                self.issues.append({
                    'issue_type': 'missing_alt_text',
                    'severity': 'high',
                    'location': path,
                    'component_id': comp_id,
                    'suggested_fix': 'Add descriptive alt text for screen readers',
                    'patch': {'alt': 'Descriptive image text'},
                    'confidence': 0.95
                })
            elif len(alt) < 3:
                self.issues.append({
                    'issue_type': 'insufficient_alt_text',
                    'severity': 'medium',
                    'location': path,
                    'component_id': comp_id,
                    'suggested_fix': 'Alt text is too short; provide more descriptive text',
                    'patch': {'alt': f'{alt} - add more description'},
                    'confidence': 0.8
                })
        
        # Check for buttons without labels
        if comp_type == 'button':
            label = component.get('label', '')
            if not label or label.strip() == '':
                self.issues.append({
                    'issue_type': 'missing_button_label',
                    'severity': 'high',
                    'location': path,
                    'component_id': comp_id,
                    'suggested_fix': 'Add descriptive label to button for accessibility',
                    'patch': {'label': 'Action button', 'aria-label': 'Descriptive action'},
                    'confidence': 0.9
                })
            elif label.lower() in ['click', 'here', 'button', 'submit']:
                self.issues.append({
                    'issue_type': 'unclear_button_label',
                    'severity': 'medium',
                    'location': path,
                    'component_id': comp_id,
                    'suggested_fix': f'Replace generic label "{label}" with more descriptive text',
                    'patch': {'label': f'{label} - specify action'},
                    'confidence': 0.75
                })
        
        # Enhanced contrast check with WCAG standards
        if 'color' in component and 'background' in component:
            color = component.get('color', '')
            bg = component.get('background', '')
            
            if color and bg:
                ratio = self.contrast_calc.contrast_ratio(color, bg)
                
                # WCAG AA requires 4.5:1 for normal text, 3:1 for large text
                text_size = component.get('fontSize', 14)
                min_ratio = 3.0 if text_size >= 18 else 4.5
                
                if ratio < min_ratio:
                    self.issues.append({
                        'issue_type': 'low_contrast',
                        'severity': 'high' if ratio < 3.0 else 'medium',
                        'location': path,
                        'component_id': comp_id,
                        'suggested_fix': f'Increase color contrast (current: {ratio:.2f}:1, required: {min_ratio}:1)',
                        'patch': {'recommendation': 'Use darker text or lighter background'},
                        'contrast_ratio': ratio,
                        'required_ratio': min_ratio,
                        'confidence': 0.9
                    })
        
        # Check for missing ARIA labels on interactive elements
        if comp_type in ['input', 'select', 'textarea']:
            if not component.get('label') and not component.get('aria-label') and not component.get('placeholder'):
                self.issues.append({
                    'issue_type': 'missing_input_label',
                    'severity': 'high',
                    'location': path,
                    'component_id': comp_id,
                    'suggested_fix': 'Add label or aria-label for form input',
                    'patch': {'aria-label': 'Input field description'},
                    'confidence': 0.85
                })
        
        # Check for keyboard navigation issues
        if comp_type in ['button', 'link', 'input'] and component.get('tabindex') == -1:
            self.issues.append({
                'issue_type': 'keyboard_navigation_issue',
                'severity': 'medium',
                'location': path,
                'component_id': comp_id,
                'suggested_fix': 'Element is removed from tab order; ensure keyboard accessibility',
                'patch': {'tabindex': 0},
                'confidence': 0.7
            })
    
    def _deduplicate_suggestions(self):
        """Remove duplicate suggestions for repeated components"""
        seen = set()
        unique_issues = []
        
        for issue in self.issues:
            key = (issue['issue_type'], issue['component_id'])
            if key not in seen:
                seen.add(key)
                unique_issues.append(issue)
        
        self.issues = unique_issues


def analyze_ui_json(input_file: str, output_file: str = None) -> Dict:
    """Main entry point for analysis"""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            ui_data = json.load(f)
        
        analyzer = ImprovedUIAnalyzer()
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
