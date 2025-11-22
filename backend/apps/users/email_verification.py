"""
Email Verification Service
SECURITY: Implements secure email verification with time-limited tokens
"""

import secrets
from datetime import timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()


class EmailVerificationService:
    """Service for handling email verification"""

    TOKEN_EXPIRY_HOURS = 24

    @staticmethod
    def generate_token():
        """Generate a secure random token"""
        return secrets.token_urlsafe(32)

    @classmethod
    def create_verification_token(cls, user):
        """Create verification token for user"""
        token = cls.generate_token()
        user.email_verification_token = token
        user.email_verification_sent_at = timezone.now()
        user.save(update_fields=['email_verification_token', 'email_verification_sent_at'])
        return token

    @classmethod
    def send_verification_email(cls, user, request=None):
        """Send verification email to user"""
        token = cls.create_verification_token(user)

        # Build verification URL
        if request:
            base_url = request.build_absolute_uri('/')[:-1]
        else:
            base_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')

        verification_url = f"{base_url}/verify-email/{token}"

        # Send email
        subject = 'Verify your email - ReAnalytics & Consulting'
        message = f'''
Hello {user.first_name},

Thank you for registering with ReAnalytics & Consulting.

Please verify your email address by clicking the link below:
{verification_url}

This link will expire in {cls.TOKEN_EXPIRY_HOURS} hours.

If you did not create this account, please ignore this email.

Best regards,
ReAnalytics & Consulting Team
        '''

        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@reanalytics.com'),
            recipient_list=[user.email],
            fail_silently=False,
        )

        return True

    @classmethod
    def verify_email(cls, token):
        """Verify email with token"""
        try:
            user = User.objects.get(email_verification_token=token)
        except User.DoesNotExist:
            return False, "Invalid verification token"

        # Check if token is expired
        if user.email_verification_sent_at:
            expiry_time = user.email_verification_sent_at + timedelta(hours=cls.TOKEN_EXPIRY_HOURS)
            if timezone.now() > expiry_time:
                return False, "Verification token has expired"

        # Mark email as verified
        user.is_verified = True
        user.email_verified_at = timezone.now()
        user.email_verification_token = ''  # Clear token
        user.save(update_fields=['is_verified', 'email_verified_at', 'email_verification_token'])

        return True, "Email verified successfully"

    @classmethod
    def resend_verification_email(cls, user, request=None):
        """Resend verification email"""
        if user.is_verified:
            return False, "Email already verified"

        # Check if we sent an email recently (prevent spam)
        if user.email_verification_sent_at:
            time_since_last_email = timezone.now() - user.email_verification_sent_at
            if time_since_last_email < timedelta(minutes=5):
                return False, "Please wait 5 minutes before requesting another verification email"

        cls.send_verification_email(user, request)
        return True, "Verification email sent"
