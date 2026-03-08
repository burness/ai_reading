import sys
import os
import unittest
import argparse
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_tests(test_type='all', verbose=2):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    tests_dir = Path(__file__).parent
    
    if test_type == 'all':
        suite.addTests(loader.discover(tests_dir, pattern='test_*.py'))
    elif test_type == 'unit':
        test_files = [
            'test_arxiv_service.py',
            'test_pdf_service.py',
            'test_translation_service.py',
            'test_database.py',
            'test_app.py'
        ]
        for test_file in test_files:
            test_path = tests_dir / test_file
            if test_path.exists():
                suite.addTests(loader.discover(tests_dir, pattern=test_file))
    elif test_type == 'integration':
        suite.addTests(loader.discover(tests_dir, pattern='test_integration.py'))
    else:
        print(f"Unknown test type: {test_type}")
        return
    
    runner = unittest.TextTestRunner(verbosity=verbose)
    result = runner.run(suite)
    
    print("\n" + "="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run tests for AI Reading project')
    parser.add_argument(
        '--type',
        choices=['all', 'unit', 'integration'],
        default='all',
        help='Type of tests to run (default: all)'
    )
    parser.add_argument(
        '-v', '--verbose',
        type=int,
        default=2,
        help='Verbosity level (default: 2)'
    )
    
    args = parser.parse_args()
    
    success = run_tests(test_type=args.type, verbose=args.verbose)
    
    sys.exit(0 if success else 1)
