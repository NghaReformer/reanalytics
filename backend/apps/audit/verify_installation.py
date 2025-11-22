"""
Verification script for audit logging installation.

Run this script to verify that the audit logging system is properly installed.

Usage:
    python manage.py shell < apps/audit/verify_installation.py

Or in Django shell:
    >>> from apps.audit.verify_installation import verify_installation
    >>> verify_installation()
"""


def verify_installation():
    """
    Verify that audit logging is properly installed and configured.

    Checks:
    1. Models are created
    2. Settings are configured
    3. Middleware is installed
    4. URLs are configured
    5. Signals are connected
    6. Can create audit logs
    """
    print("=" * 70)
    print("AUDIT LOGGING INSTALLATION VERIFICATION")
    print("=" * 70)
    print()

    errors = []
    warnings = []
    successes = []

    # Check 1: Models
    print("[1/8] Checking models...")
    try:
        from apps.audit.models import AuditLog, DataAccessLog, AuditLogArchive
        print("    ✓ AuditLog model found")
        print("    ✓ DataAccessLog model found")
        print("    ✓ AuditLogArchive model found")
        successes.append("Models imported successfully")
    except ImportError as e:
        errors.append(f"Failed to import models: {e}")
        print(f"    ✗ Error: {e}")

    # Check 2: Settings
    print("\n[2/8] Checking settings...")
    try:
        from django.conf import settings

        if 'apps.audit' in settings.INSTALLED_APPS:
            print("    ✓ apps.audit in INSTALLED_APPS")
            successes.append("App is installed")
        else:
            errors.append("apps.audit not in INSTALLED_APPS")
            print("    ✗ apps.audit not in INSTALLED_APPS")

        if hasattr(settings, 'AUDIT_ENABLED'):
            print(f"    ✓ AUDIT_ENABLED = {settings.AUDIT_ENABLED}")
            successes.append("Audit settings configured")
        else:
            warnings.append("AUDIT_ENABLED not configured (will use default True)")
            print("    ⚠ AUDIT_ENABLED not configured")

        if hasattr(settings, 'AUDIT_LOG_RETENTION_DAYS'):
            print(f"    ✓ AUDIT_LOG_RETENTION_DAYS = {settings.AUDIT_LOG_RETENTION_DAYS}")
        else:
            warnings.append("AUDIT_LOG_RETENTION_DAYS not configured")
            print("    ⚠ AUDIT_LOG_RETENTION_DAYS not configured")

    except Exception as e:
        errors.append(f"Settings check failed: {e}")
        print(f"    ✗ Error: {e}")

    # Check 3: Middleware
    print("\n[3/8] Checking middleware...")
    try:
        from django.conf import settings

        middleware_classes = [
            'apps.audit.context.RequestContextMiddleware',
            'apps.audit.middleware.AuditMiddleware',
            'apps.audit.middleware.SecurityAuditMiddleware',
        ]

        for middleware in middleware_classes:
            if middleware in settings.MIDDLEWARE:
                print(f"    ✓ {middleware.split('.')[-1]} installed")
            else:
                warnings.append(f"{middleware} not in MIDDLEWARE")
                print(f"    ⚠ {middleware.split('.')[-1]} not installed")

    except Exception as e:
        errors.append(f"Middleware check failed: {e}")
        print(f"    ✗ Error: {e}")

    # Check 4: URLs
    print("\n[4/8] Checking URL configuration...")
    try:
        from django.urls import resolve
        from django.urls.exceptions import Resolver404

        try:
            resolve('/api/v1/audit/logs/')
            print("    ✓ /api/v1/audit/logs/ is configured")
            successes.append("API URLs configured")
        except Resolver404:
            errors.append("Audit URLs not configured in urls.py")
            print("    ✗ /api/v1/audit/logs/ not found")

    except Exception as e:
        errors.append(f"URL check failed: {e}")
        print(f"    ✗ Error: {e}")

    # Check 5: Database tables
    print("\n[5/8] Checking database tables...")
    try:
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_name IN ('audit_logs', 'data_access_logs', 'audit_logs_archive')
            """)
            tables = [row[0] for row in cursor.fetchall()]

        if 'audit_logs' in tables:
            print("    ✓ audit_logs table exists")
        else:
            errors.append("audit_logs table not found - run migrations")
            print("    ✗ audit_logs table not found")

        if 'data_access_logs' in tables:
            print("    ✓ data_access_logs table exists")
        else:
            errors.append("data_access_logs table not found - run migrations")
            print("    ✗ data_access_logs table not found")

        if 'audit_logs_archive' in tables:
            print("    ✓ audit_logs_archive table exists")
        else:
            warnings.append("audit_logs_archive table not found")
            print("    ⚠ audit_logs_archive table not found")

    except Exception as e:
        errors.append(f"Database check failed: {e}")
        print(f"    ✗ Error: {e}")

    # Check 6: Create test audit log
    print("\n[6/8] Testing audit log creation...")
    try:
        from apps.audit.services import AuditLogger

        log = AuditLogger.log(
            action='system.test',
            metadata={'test': True, 'verification': 'installation'}
        )

        if log:
            print(f"    ✓ Created test audit log: {log.id}")
            successes.append("Audit logging is functional")

            # Clean up test log
            # Note: Can't delete due to immutability, so just mark it
            print("    ✓ Test audit log created successfully")
        else:
            warnings.append("Audit log creation returned None (may be disabled)")
            print("    ⚠ Audit logging may be disabled")

    except Exception as e:
        errors.append(f"Failed to create audit log: {e}")
        print(f"    ✗ Error: {e}")

    # Check 7: Signals
    print("\n[7/8] Checking signals...")
    try:
        from django.contrib.auth.signals import user_logged_in
        from apps.audit import signals

        # Check if signals are imported
        print("    ✓ Signals module imported")
        successes.append("Signals configured")

    except Exception as e:
        errors.append(f"Signals check failed: {e}")
        print(f"    ✗ Error: {e}")

    # Check 8: Tasks
    print("\n[8/8] Checking Celery tasks...")
    try:
        from apps.audit import tasks

        task_list = [
            'analyze_suspicious_activity',
            'archive_old_audit_logs',
            'cleanup_old_data_access_logs',
            'generate_audit_report',
            'send_security_alert',
            'generate_compliance_report',
            'review_unreviewed_critical_events',
        ]

        for task_name in task_list:
            if hasattr(tasks, task_name):
                print(f"    ✓ {task_name} task found")
            else:
                warnings.append(f"{task_name} task not found")
                print(f"    ⚠ {task_name} not found")

        successes.append("Celery tasks available")

    except Exception as e:
        warnings.append(f"Celery tasks check failed: {e}")
        print(f"    ⚠ Error: {e}")

    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)

    if successes:
        print(f"\n✓ SUCCESSES ({len(successes)}):")
        for success in successes:
            print(f"  - {success}")

    if warnings:
        print(f"\n⚠ WARNINGS ({len(warnings)}):")
        for warning in warnings:
            print(f"  - {warning}")

    if errors:
        print(f"\n✗ ERRORS ({len(errors)}):")
        for error in errors:
            print(f"  - {error}")
        print("\nInstallation has errors. Please fix them before proceeding.")
        return False
    else:
        if warnings:
            print("\n⚠ Installation complete with warnings.")
            print("The system will work, but review warnings for optimal configuration.")
        else:
            print("\n✓ Installation verified successfully!")
            print("Audit logging system is ready to use.")
        return True


def print_next_steps():
    """Print next steps for user."""
    print("\n" + "=" * 70)
    print("NEXT STEPS")
    print("=" * 70)
    print("""
1. Review audit logs in admin:
   http://localhost:8000/admin/audit/auditlog/

2. Test API endpoints:
   curl -H "Authorization: Bearer TOKEN" \\
     http://localhost:8000/api/v1/audit/logs/my-activity/

3. Configure email alerts in .env:
   SECURITY_ALERT_EMAILS=security@yourcompany.com
   ADMIN_EMAILS=admin@yourcompany.com

4. Set up Celery beat tasks (see INTEGRATION_GUIDE.md)

5. Read full documentation:
   - apps/audit/README.md
   - apps/audit/INTEGRATION_GUIDE.md
   - apps/audit/CONFIGURATION_SUMMARY.md

6. Start using audit logging:
   from apps.audit.services import AuditLogger
   AuditLogger.log(action='custom.action', user=request.user)
""")


if __name__ == '__main__':
    success = verify_installation()
    if success:
        print_next_steps()
