#!/usr/bin/env python3
"""
Simple temporal script to test UTF-8 encoding in all admin.py files.
No Django installation required.
"""
from pathlib import Path
import sys

def test_file_encoding(file_path):
    """Test if a file can be read as UTF-8 and compiled"""
    try:
        # Test 1: Read as UTF-8
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Test 2: Compile (check for syntax errors)
        compile(content, str(file_path), 'exec')

        return True, None

    except UnicodeDecodeError as e:
        return False, f"UTF-8 decode error at position {e.start}: {e.reason}"

    except SyntaxError as e:
        return False, f"Syntax error at line {e.lineno}: {e.msg}"

    except Exception as e:
        return False, f"Other error: {str(e)}"

def main():
    """Main test function"""
    backend_dir = Path('/mnt/d/scripts_path/reanalytics/backend')
    admin_files = sorted(backend_dir.glob('apps/*/admin.py'))

    print("Testing UTF-8 encoding in admin.py files...\n")
    print("="*70)

    passed = []
    failed = []

    for admin_file in admin_files:
        app_name = admin_file.parent.name
        success, error = test_file_encoding(admin_file)

        if success:
            print(f"[✓ PASS] {app_name}/admin.py")
            passed.append(app_name)
        else:
            print(f"[✗ FAIL] {app_name}/admin.py")
            print(f"         {error}")
            failed.append((app_name, error))

    print("="*70)
    print(f"\nResults: {len(passed)} passed, {len(failed)} failed")
    print("="*70)

    if failed:
        print("\nFailed files:")
        for app, error in failed:
            print(f"\n  {app}/admin.py:")
            print(f"    {error}")
        print()
        return False
    else:
        print("\n✓ All admin.py files passed UTF-8 encoding and syntax checks!")
        print()
        return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
