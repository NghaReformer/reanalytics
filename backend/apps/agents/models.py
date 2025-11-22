"""
Agent models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from apps.core.fields import EncryptedTextField, EncryptedEmailField, EncryptedCharField, EncryptedJSONField


def generate_agent_code():
    """
    Generate secure random agent code
    SECURITY: Uses UUID for unpredictable agent codes
    """
    return f"AGT-{uuid.uuid4().hex[:8].upper()}"


class Agent(models.Model):
    """Agent/Referral system"""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('terminated', 'Terminated'),
    ]

    VERIFICATION_STATUS_CHOICES = [
        ('unverified', 'Unverified'),
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_profile'
    )
    agent_code = models.CharField(
        _('agent code'),
        max_length=20,
        unique=True,
        default=generate_agent_code,
        help_text='Unique agent code (auto-generated)'
    )

    # Personal Information
    first_name = models.CharField(_('first name'), max_length=100, blank=True)
    last_name = models.CharField(_('last name'), max_length=100, blank=True)
    email = models.EmailField(_('email'), blank=True)
    phone = models.CharField(_('phone'), max_length=50, blank=True)

    # Geographic Information
    country = models.ForeignKey(
        'geography.Country',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agents'
    )
    region = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agents'
    )
    city = models.CharField(_('city'), max_length=100, blank=True)
    address = models.TextField(_('address'), blank=True)

    # Agent Hierarchy
    parent_agent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='downline_agents',
        help_text='Direct upline agent'
    )

    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    tier_level = models.IntegerField(_('tier level'), default=1)
    referral_link_slug = models.SlugField(_('referral link slug'), max_length=100, unique=True)

    # Payment Information (ENCRYPTED - DO NOT LOG OR DISPLAY IN PLAIN TEXT)
    # SECURITY: All sensitive financial data is encrypted at rest using Fernet AES-128
    payment_email = EncryptedEmailField(_('payment email'), blank=True, help_text='Encrypted email for payments')
    payment_method = models.CharField(
        _('payment method'),
        max_length=50,
        blank=True,
        choices=[
            ('bank_transfer', 'Bank Transfer'),
            ('paypal', 'PayPal'),
            ('stripe', 'Stripe'),
        ]
    )
    bank_account_info_encrypted = EncryptedJSONField(
        _('bank account info'),
        default=dict,
        blank=True,
        help_text='Encrypted JSON: {account_number, routing_number, account_type, bank_name}'
    )
    paypal_email = EncryptedEmailField(_('PayPal email'), blank=True, help_text='Encrypted PayPal email address')
    stripe_account_id = models.CharField(_('Stripe account ID'), max_length=255, blank=True)

    # Tax & Compliance (ENCRYPTED)
    tax_id = EncryptedCharField(_('tax ID'), max_length=50, blank=True, help_text='Encrypted SSN/EIN/Tax ID')
    tax_country = models.CharField(_('tax country'), max_length=2, blank=True)

    # Verification
    verification_status = models.CharField(
        _('verification status'),
        max_length=20,
        choices=VERIFICATION_STATUS_CHOICES,
        default='unverified'
    )
    verification_documents = models.JSONField(_('verification documents'), default=dict, blank=True)
    verified_at = models.DateTimeField(_('verified at'), null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_agents'
    )

    # Approval
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_agents'
    )
    approved_at = models.DateTimeField(_('approved at'), null=True, blank=True)
    rejection_reason = models.TextField(_('rejection reason'), blank=True)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'agents'
        verbose_name = _('agent')
        verbose_name_plural = _('agents')
        indexes = [
            # Unique field indexes
            models.Index(fields=['agent_code']),
            models.Index(fields=['referral_link_slug']),
            # Foreign key indexes
            models.Index(fields=['user']),
            models.Index(fields=['parent_agent']),
            models.Index(fields=['country']),
            models.Index(fields=['region']),
            models.Index(fields=['verified_by']),
            models.Index(fields=['approved_by']),
            # Query filter indexes
            models.Index(fields=['status']),
            models.Index(fields=['verification_status']),
            models.Index(fields=['tier_level']),
            models.Index(fields=['email']),
            # Timestamp indexes
            models.Index(fields=['created_at']),
            models.Index(fields=['verified_at']),
            models.Index(fields=['approved_at']),
            # Composite indexes for common queries (CRITICAL FOR PERFORMANCE)
            models.Index(fields=['status', 'tier_level'], name='agent_status_tier_idx'),
            models.Index(fields=['created_at', 'status'], name='agent_created_status_idx'),
            models.Index(fields=['parent_agent', 'status'], name='agent_parent_status_idx'),
            models.Index(fields=['status', 'verification_status'], name='agent_status_verif_idx'),
            models.Index(fields=['country', 'status'], name='agent_country_status_idx'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.agent_code} - {self.user.get_full_name()}"

    def clean(self):
        """
        Validate model fields including parent_agent hierarchy
        SECURITY: Prevents circular references and infinite loops
        """
        super().clean()

        # Prevent self-referencing
        if self.parent_agent and self.parent_agent.pk == self.pk:
            raise ValidationError({
                'parent_agent': 'Agent cannot be their own parent'
            })

        # Prevent circular references by checking the entire hierarchy
        if self.parent_agent:
            visited = set([self.pk])
            current = self.parent_agent
            max_depth = 100  # Prevent infinite loops in case of data corruption
            depth = 0

            while current and depth < max_depth:
                if current.pk in visited:
                    raise ValidationError({
                        'parent_agent': 'Circular reference detected in agent hierarchy. '
                                      f'Agent {current.agent_code} creates a cycle.'
                    })
                visited.add(current.pk)
                current = current.parent_agent
                depth += 1

            if depth >= max_depth:
                raise ValidationError({
                    'parent_agent': f'Agent hierarchy too deep (max {max_depth} levels). '
                                  'This may indicate a circular reference.'
                })

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)


class AgentRelationship(models.Model):
    """Multi-level agent relationships"""

    id = models.AutoField(primary_key=True)
    agent = models.ForeignKey(
        Agent,
        on_delete=models.CASCADE,
        related_name='parent_relationships'
    )
    parent_agent = models.ForeignKey(
        Agent,
        on_delete=models.CASCADE,
        related_name='child_relationships'
    )
    level = models.IntegerField(_('level'), help_text='1 = direct, 2 = second level, etc.')
    established_at = models.DateTimeField(_('established at'), auto_now_add=True)

    class Meta:
        db_table = 'agent_relationships'
        verbose_name = _('agent relationship')
        verbose_name_plural = _('agent relationships')
        unique_together = [['agent', 'parent_agent']]
        indexes = [
            models.Index(fields=['agent']),
            models.Index(fields=['parent_agent']),
            models.Index(fields=['level']),
        ]

    def __str__(self):
        return f"{self.agent.agent_code} → {self.parent_agent.agent_code} (L{self.level})"
