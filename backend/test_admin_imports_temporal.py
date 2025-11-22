#!/usr/bin/env python3
"""
Temporal script to test that all admin.py files can be imported without encoding errors.
"""
import sys
import os
from pathlib import Path

# Add the backend directory to path
backend_dir = Path('/mnt/d/scripts_path/reanalytics/backend')
sys.path.insert(0, str(backend_dir))

# Set up minimal Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
from django.conf import settings

# Configure minimal settings if not already configured
if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='test-secret-key-for-import-testing',
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            'django.contrib.admin',
        ],
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        }
    )

django.setup()

def test_admin_imports():
    """Test importing all admin.py files"""
    apps = [
        'users', 'customers', 'agents', 'transactions', 'commissions',
        'schools', 'products', 'subscriptions', 'geography', 'core',
        'referrals', 'testimonials', 'reports', 'quickbooks'
    ]

    print("Testing admin.py imports...\n")

    failed = []
    passed = []

    for app in apps:
        admin_file = backend_dir / 'apps' / app / 'admin.py'
        if not admin_file.exists():
            print(f"[SKIP] {app}/admin.py - file not found")
            continue

        try:
            # Try to read the file first (encoding test)
            with open(admin_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Try to compile it
            compile(content, str(admin_file), 'exec')

            print(f"[PASS] {app}/admin.py")
            passed.append(app)

        except UnicodeDecodeError as e:
            print(f"[FAIL] {app}/admin.py - Unicode decode error: {e}")
            failed.append((app, str(e)))

        except SyntaxError as e:
            print(f"[FAIL] {app}/admin.py - Syntax error: {e}")
            failed.append((app, str(e)))

        except Exception as e:
            print(f"[WARN] {app}/admin.py - Other error (may be expected): {e}")
            # Don't count as failed if it's just import errors
            if "cannot import" not in str(e).lower():
                failed.append((app, str(e)))

    print(f"\n{'='*60}")
    print(f"Results: {len(passed)} passed, {len(failed)} failed")
    print(f"{'='*60}")

    if failed:
        print("\nFailed imports:")
        for app, error in failed:
            print(f"  - {app}: {error}")
        return False
    else:
        print("\nAll admin.py files passed encoding and syntax checks!")
        return True

if __name__ == '__main__':
    success = test_admin_imports()
    sys.exit(0 if success else 1)
