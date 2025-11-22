"""
User and email notification Celery tasks

This module handles all email-related background tasks including:
- Welcome emails
- Email verification
- Password reset
- Transaction confirmations
- Generic email sending
"""

import logging
from typing import Dict, Optional, List

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    time_limit=180,
    soft_time_limit=150,
    queue='low'
)
def send_email_task(
    self,
    to_email: str,
    subject: str,
    template: str,
    context: Optional[Dict] = None,
    from_email: Optional[str] = None,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None,
    attachments: Optional[List[Dict]] = None
) -> dict:
    """
    Generic email sending task using Django templates.

    Args:
        to_email: Recipient email address
        subject: Email subject
        template: Path to HTML email template
        context: Template context dictionary
        from_email: Sender email (optional, uses DEFAULT_FROM_EMAIL)
        cc: CC recipients list
        bcc: BCC recipients list
        attachments: List of attachment dicts with 'filename' and 'content' keys

    Returns:
        dict: Email send result
    """
    try:
        # Set defaults
        if context is None:
            context = {}

        if from_email is None:
            from_email = settings.DEFAULT_FROM_EMAIL

        # Add common context variables
        context.update({
            'site_name': 'ReAnalytics & Consulting',
            'site_url': settings.FRONTEND_URL if hasattr(settings, 'FRONTEND_URL') else 'https://reanalytics.com',
            'support_email': settings.DEFAULT_FROM_EMAIL,
        })

        # Render HTML email
        try:
            html_content = render_to_string(template, context)
        except Exception as e:
            logger.error(f"Error rendering email template {template}: {e}")
            # Fallback to plain text
            html_content = f"<html><body><p>Email content not available</p></body></html>"

        # Create plain text version
        text_content = strip_tags(html_content)

        # Create email message
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=[to_email],
            cc=cc or [],
            bcc=bcc or [],
        )

        email.attach_alternative(html_content, "text/html")

        # Add attachments if provided
        if attachments:
            for attachment in attachments:
                email.attach(
                    attachment['filename'],
                    attachment['content'],
                    attachment.get('mimetype', 'application/octet-stream')
                )

        # Send email
        email.send(fail_silently=False)

        logger.info(f"Sent email to {to_email}: {subject}")

        return {
            'success': True,
            'to_email': to_email,
            'subject': subject,
        }

    except Exception as e:
        logger.exception(f"Error sending email to {to_email}: {e}")

        # Retry for transient errors
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'to_email': to_email,
        }


@shared_task(queue='low')
def send_welcome_email(user_id: str) -> dict:
    """
    Send welcome email to new user.

    Args:
        user_id: UUID of the user

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.models import User

        user = User.objects.get(pk=user_id)

        context = {
            'user_name': user.get_full_name() or user.username,
            'email': user.email,
        }

        return send_email_task.delay(
            to_email=user.email,
            subject='Welcome to ReAnalytics & Consulting',
            template='emails/welcome.html',
            context=context
        )

    except Exception as e:
        logger.error(f"Error sending welcome email for user {user_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(queue='low')
def send_email_verification(user_id: str, verification_token: str) -> dict:
    """
    Send email verification link to user.

    Args:
        user_id: UUID of the user
        verification_token: Email verification token

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.models import User

        user = User.objects.get(pk=user_id)

        # Generate verification URL
        frontend_url = settings.FRONTEND_URL if hasattr(settings, 'FRONTEND_URL') else 'https://reanalytics.com'
        verification_url = f"{frontend_url}/verify-email?token={verification_token}"

        context = {
            'user_name': user.get_full_name() or user.username,
            'verification_url': verification_url,
            'verification_token': verification_token,
        }

        return send_email_task.delay(
            to_email=user.email,
            subject='Verify Your Email Address',
            template='emails/email_verification.html',
            context=context
        )

    except Exception as e:
        logger.error(f"Error sending email verification for user {user_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(queue='low')
def send_password_reset_email(user_id: str, reset_token: str) -> dict:
    """
    Send password reset email to user.

    Args:
        user_id: UUID of the user
        reset_token: Password reset token

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.models import User

        user = User.objects.get(pk=user_id)

        # Generate reset URL
        frontend_url = settings.FRONTEND_URL if hasattr(settings, 'FRONTEND_URL') else 'https://reanalytics.com'
        reset_url = f"{frontend_url}/reset-password?token={reset_token}"

        context = {
            'user_name': user.get_full_name() or user.username,
            'reset_url': reset_url,
            'reset_token': reset_token,
        }

        return send_email_task.delay(
            to_email=user.email,
            subject='Password Reset Request',
            template='emails/password_reset.html',
            context=context
        )

    except Exception as e:
        logger.error(f"Error sending password reset email for user {user_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(queue='low')
def send_agent_approval_notification(agent_id: str) -> dict:
    """
    Send notification to agent when their application is approved.

    Args:
        agent_id: UUID of the agent

    Returns:
        dict: Email send result
    """
    try:
        from apps.agents.models import Agent

        agent = Agent.objects.select_related('user').get(pk=agent_id)

        # Generate agent dashboard URL
        frontend_url = settings.FRONTEND_URL if hasattr(settings, 'FRONTEND_URL') else 'https://reanalytics.com'
        dashboard_url = f"{frontend_url}/agent/dashboard"

        context = {
            'agent_name': agent.user.get_full_name(),
            'agent_code': agent.agent_code,
            'referral_link': f"{frontend_url}/ref/{agent.referral_link_slug}",
            'dashboard_url': dashboard_url,
        }

        return send_email_task.delay(
            to_email=agent.email or agent.user.email,
            subject='Agent Application Approved',
            template='emails/agent_approved.html',
            context=context
        )

    except Exception as e:
        logger.error(f"Error sending agent approval notification for {agent_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(queue='low')
def send_agent_rejection_notification(agent_id: str, reason: str) -> dict:
    """
    Send notification to agent when their application is rejected.

    Args:
        agent_id: UUID of the agent
        reason: Rejection reason

    Returns:
        dict: Email send result
    """
    try:
        from apps.agents.models import Agent

        agent = Agent.objects.select_related('user').get(pk=agent_id)

        context = {
            'agent_name': agent.user.get_full_name(),
            'rejection_reason': reason,
        }

        return send_email_task.delay(
            to_email=agent.email or agent.user.email,
            subject='Agent Application Update',
            template='emails/agent_rejected.html',
            context=context
        )

    except Exception as e:
        logger.error(f"Error sending agent rejection notification for {agent_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def send_bulk_email(
    self,
    recipient_ids: List[str],
    subject: str,
    template: str,
    context: Optional[Dict] = None
) -> dict:
    """
    Send bulk emails to multiple recipients.

    Args:
        recipient_ids: List of user/customer IDs
        subject: Email subject
        template: Email template path
        context: Shared template context

    Returns:
        dict: Bulk send result
    """
    try:
        from apps.users.models import User

        sent_count = 0
        failed_count = 0
        errors = []

        for user_id in recipient_ids:
            try:
                user = User.objects.get(pk=user_id)

                # Merge user-specific context
                user_context = context.copy() if context else {}
                user_context.update({
                    'user_name': user.get_full_name() or user.username,
                    'user_email': user.email,
                })

                send_email_task.delay(
                    to_email=user.email,
                    subject=subject,
                    template=template,
                    context=user_context
                )

                sent_count += 1

            except Exception as e:
                logger.error(f"Error sending bulk email to user {user_id}: {e}")
                failed_count += 1
                errors.append({
                    'user_id': str(user_id),
                    'error': str(e),
                })

        return {
            'success': True,
            'sent_count': sent_count,
            'failed_count': failed_count,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error sending bulk emails: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(queue='low')
def send_system_alert_email(
    alert_type: str,
    message: str,
    severity: str = 'warning',
    metadata: Optional[Dict] = None
) -> dict:
    """
    Send system alert email to administrators.

    Args:
        alert_type: Type of alert (e.g., 'payment_failure', 'api_error')
        message: Alert message
        severity: Alert severity (info, warning, error, critical)
        metadata: Additional alert metadata

    Returns:
        dict: Email send result
    """
    try:
        # Get admin emails from settings
        admin_emails = [email for name, email in settings.ADMINS] if hasattr(settings, 'ADMINS') else []

        if not admin_emails:
            logger.warning("No admin emails configured for system alerts")
            return {'success': False, 'error': 'No admin emails configured'}

        context = {
            'alert_type': alert_type,
            'message': message,
            'severity': severity,
            'metadata': metadata or {},
            'timestamp': timezone.now().isoformat(),
        }

        # Send to all admins
        for admin_email in admin_emails:
            send_email_task.delay(
                to_email=admin_email,
                subject=f'System Alert: {alert_type} [{severity.upper()}]',
                template='emails/system_alert.html',
                context=context
            )

        logger.info(f"Sent system alert email: {alert_type} ({severity})")

        return {
            'success': True,
            'alert_type': alert_type,
            'recipients': len(admin_emails),
        }

    except Exception as e:
        logger.error(f"Error sending system alert email: {e}")
        return {'success': False, 'error': str(e)}
