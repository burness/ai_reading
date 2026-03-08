#!/usr/bin/env python3
"""Test script for LaTeX translation workflow."""

import sys
import os

backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, backend_path)

from backend.services.arxiv_service import ArxivService
from backend.services.latex_service import LatexService
import json

def test_latex_workflow():
    """Test the complete LaTeX translation workflow."""
    
    arxiv_id = '2301.00001'
    
    print("=" * 80)
    print(f"Testing LaTeX Translation Workflow for {arxiv_id}")
    print("=" * 80)
    
    # Step 1: Check if LaTeX source is available
    print("\n[Step 1] Checking LaTeX source availability...")
    arxiv_service = ArxivService()
    has_latex = arxiv_service.check_latex_source_available(arxiv_id)
    print(f"LaTeX source available: {has_latex}")
    
    if not has_latex:
        print("LaTeX source not available, exiting...")
        return
    
    # Step 2: Download LaTeX source
    print("\n[Step 2] Downloading LaTeX source...")
    try:
        latex_dir = arxiv_service.download_latex_source(arxiv_id)
        print(f"LaTeX source downloaded to: {latex_dir}")
    except Exception as e:
        print(f"Error downloading LaTeX source: {str(e)}")
        return
    
    # Step 3: Parse LaTeX content
    print("\n[Step 3] Parsing LaTeX content...")
    latex_service = LatexService()
    try:
        parsed = latex_service.parse_latex_file(latex_dir)
        
        print(f"\nMetadata:")
        print(json.dumps(parsed['metadata'], indent=2, ensure_ascii=False))
        
        print(f"\nStatistics:")
        print(f"  - Total text segments: {len(parsed['text_segments'])}")
        print(f"  - Total images: {len(parsed['images'])}")
        print(f"  - Total figures: {len(parsed['figures'])}")
        print(f"  - Total tables: {len(parsed['tables'])}")
        
        if parsed['figures']:
            print(f"\nFigures found:")
            for i, fig in enumerate(parsed['figures'], 1):
                print(f"  {i}. {fig.get('caption', 'No caption')}")
                for img in fig.get('images', []):
                    print(f"     - Image: {img.get('path')}")
        
        if parsed['tables']:
            print(f"\nTables found:")
            for i, tab in enumerate(parsed['tables'], 1):
                print(f"  {i}. {tab.get('caption', 'No caption')}")
        
    except Exception as e:
        print(f"Error parsing LaTeX: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 4: Convert to Markdown
    print("\n[Step 4] Converting to Markdown...")
    try:
        markdown = latex_service.parser.to_markdown(parsed)
        
        output_file = f'/Users/duanshishi/git_repos/tools/ai_reading/test_latex_{arxiv_id}.md'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown)
        
        print(f"Markdown saved to: {output_file}")
        print(f"Markdown length: {len(markdown)} characters")
        
        print("\n" + "=" * 80)
        print("First 500 characters of Markdown:")
        print("=" * 80)
        print(markdown[:500])
        
    except Exception as e:
        print(f"Error converting to Markdown: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "=" * 80)
    print("LaTeX Translation Workflow Test Completed Successfully!")
    print("=" * 80)

if __name__ == '__main__':
    test_latex_workflow()
