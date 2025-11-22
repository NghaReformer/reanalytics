"""
Core system Celery tasks.

Includes:
- Idempotency key cleanup
- Cache maintenance
- System health checks
"""

import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name='apps.core.tasks.cleanup_expired_idempotency_keys')
def cleanup_expired_idempotency_keys():
    """
    Delete expired idempotency keys from the database.

    This task runs daily at 3 AM to prevent unbounded growth of the
    idempotency_keys table. Keys expire after 24 hours, so this cleanup
    removes all keys that have passed their expiration time.

    Returns:
        dict: Summary of cleanup operation with count of deleted keys

    Example:
        # Manual execution
        from apps.core.tasks import cleanup_expired_idempotency_keys
        result = cleanup_expired_idempotency_keys.delay()

        # Scheduled via Celery Beat (see config/celery.py)
    """
    from apps.core.models import IdempotencyKey

    try:
        deleted_count = IdempotencyKey.cleanup_expired()

        logger.info(
            f"Cleaned up {deleted_count} expired idempotency keys",
            extra={
                'task': 'cleanup_expired_idempotency_keys',
                'deleted_count': deleted_count,
                'timestamp': timezone.now().isoformat()
            }
        )

        return {
            'status': 'success',
            'deleted_count': deleted_count,
            'timestamp': timezone.now().isoformat()
        }

    except Exception as e:
        logger.error(
            f"Error cleaning up expired idempotency keys: {e}",
            extra={
                'task': 'cleanup_expired_idempotency_keys',
                'error': str(e)
            },
            exc_info=True
        )

        return {
            'status': 'error',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }


@shared_task(name='apps.core.tasks.cleanup_old_idempotency_keys')
def cleanup_old_idempotency_keys(days_old=7):
    """
    Delete idempotency keys older than specified number of days.

    This is a more aggressive cleanup that removes all keys older than
    the specified threshold, regardless of expiration status. Useful for
    preventing unbounded table growth over time.

    Args:
        days_old (int): Delete keys older than this many days (default: 7)

    Returns:
        dict: Summary of cleanup operation with count of deleted keys

    Example:
        # Delete keys older than 7 days
        from apps.core.tasks import cleanup_old_idempotency_keys
        cleanup_old_idempotency_keys.delay(days_old=7)
    """
    from apps.core.models import IdempotencyKey
    from datetime import timedelta

    try:
        cutoff_date = timezone.now() - timedelta(days=days_old)

        deleted_count, _ = IdempotencyKey.objects.filter(
            created_at__lt=cutoff_date
        ).delete()

        logger.info(
            f"Cleaned up {deleted_count} idempotency keys older than {days_old} days",
            extra={
                'task': 'cleanup_old_idempotency_keys',
                'deleted_count': deleted_count,
                'days_old': days_old,
                'cutoff_date': cutoff_date.isoformat(),
                'timestamp': timezone.now().isoformat()
            }
        )

        return {
            'status': 'success',
            'deleted_count': deleted_count,
            'days_old': days_old,
            'cutoff_date': cutoff_date.isoformat(),
            'timestamp': timezone.now().isoformat()
        }

    except Exception as e:
        logger.error(
            f"Error cleaning up old idempotency keys: {e}",
            extra={
                'task': 'cleanup_old_idempotency_keys',
                'error': str(e),
                'days_old': days_old
            },
            exc_info=True
        )

        return {
            'status': 'error',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }


@shared_task(name='apps.core.tasks.get_idempotency_stats')
def get_idempotency_stats():
    """
    Get statistics about idempotency key usage.

    Returns:
        dict: Statistics including total keys, expired keys, keys by path, etc.

    Example:
        from apps.core.tasks import get_idempotency_stats
        stats = get_idempotency_stats.delay()
    """
    from apps.core.models import IdempotencyKey
    from django.db.models import Count

    try:
        total_keys = IdempotencyKey.objects.count()
        expired_keys = IdempotencyKey.objects.filter(
            expires_at__lt=timezone.now()
        ).count()
        active_keys = total_keys - expired_keys

        # Keys by path
        keys_by_path = list(
            IdempotencyKey.objects.values('request_path')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        # Keys by user
        keys_by_user = list(
            IdempotencyKey.objects.filter(user__isnull=False)
            .values('user__email')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        stats = {
            'total_keys': total_keys,
            'active_keys': active_keys,
            'expired_keys': expired_keys,
            'top_paths': keys_by_path,
            'top_users': keys_by_user,
            'timestamp': timezone.now().isoformat()
        }

        logger.info(
            f"Idempotency stats: {total_keys} total, {active_keys} active, {expired_keys} expired",
            extra={'task': 'get_idempotency_stats', 'stats': stats}
        )

        return stats

    except Exception as e:
        logger.error(
            f"Error getting idempotency stats: {e}",
            extra={'task': 'get_idempotency_stats', 'error': str(e)},
            exc_info=True
        )

        return {
            'status': 'error',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }
