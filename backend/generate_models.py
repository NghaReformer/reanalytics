#!/usr/bin/env python
"""
Script to generate all Django models for ReAnalytics & Consulting
Run this from backend directory
"""

import os

# Geography models
GEOGRAPHY_MODELS = '''"""
Geography models for ReAnalytics & Consulting
"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Country(models.Model):
    """Countries table"""

    id = models.AutoField(primary_key=True)
    country_code = models.CharField(_('country code'), max_length=2, unique=True, help_text='ISO 3166-1 alpha-2')
    country_name = models.CharField(_('country name'), max_length=100)
    region = models.CharField(_('region'), max_length=100, blank=True, help_text='Continent or major region')
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'countries'
        verbose_name = _('country')
        verbose_name_plural = _('countries')
        ordering = ['country_name']

    def __str__(self):
        return self.country_name


class Region(models.Model):
    """Hierarchical regions (states, provinces, districts)"""

    id = models.AutoField(primary_key=True)
    country = models.ForeignKey(
        Country,
        on_delete=models.CASCADE,
        related_name='regions'
    )
    region_level = models.IntegerField(_('region level'), help_text='1 = Region 1, 2 = Region 2, etc.')
    region_code = models.CharField(_('region code'), max_length=20, blank=True)
    region_name = models.CharField(_('region name'), max_length=100)
    parent_region = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='child_regions'
    )
    latitude = models.DecimalField(_('latitude'), max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(_('longitude'), max_digits=11, decimal_places=8, null=True, blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'regions'
        verbose_name = _('region')
        verbose_name_plural = _('regions')
        indexes = [
            models.Index(fields=['country']),
            models.Index(fields=['parent_region']),
            models.Index(fields=['region_level']),
        ]
        ordering = ['region_name']

    def __str__(self):
        return f"{self.region_name} ({self.country.country_name})"
'''

# Schools models
SCHOOLS_MODELS = '''"""
Schools models for ReAnalytics & Consulting
"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class School(models.Model):
    """Schools/Organizations/Universities"""

    SCHOOL_TYPE_CHOICES = [
        ('university', 'University'),
        ('college', 'College'),
        ('high_school', 'High School'),
        ('organization', 'Organization'),
        ('company', 'Company'),
    ]

    id = models.AutoField(primary_key=True)
    school_name = models.CharField(_('school name'), max_length=255)
    school_code = models.CharField(_('school code'), max_length=50, unique=True, blank=True)
    school_type = models.CharField(_('school type'), max_length=50, choices=SCHOOL_TYPE_CHOICES, blank=True)

    # Location
    country = models.ForeignKey(
        'geography.Country',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='schools'
    )
    region = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='schools'
    )
    city = models.CharField(_('city'), max_length=100, blank=True)
    address = models.TextField(_('address'), blank=True)
    latitude = models.DecimalField(_('latitude'), max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(_('longitude'), max_digits=11, decimal_places=8, null=True, blank=True)

    # Contact
    phone = models.CharField(_('phone'), max_length=50, blank=True)
    email = models.EmailField(_('email'), blank=True)
    website = models.URLField(_('website'), max_length=500, blank=True)

    # Status
    is_active = models.BooleanField(_('active'), default=True)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'schools'
        verbose_name = _('school')
        verbose_name_plural = _('schools')
        indexes = [
            models.Index(fields=['school_name']),
            models.Index(fields=['school_code']),
            models.Index(fields=['school_type']),
            models.Index(fields=['region']),
        ]
        ordering = ['school_name']

    def __str__(self):
        return self.school_name


class SchoolFaculty(models.Model):
    """Faculties/Departments within schools"""

    id = models.AutoField(primary_key=True)
    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name='faculties'
    )
    faculty_name = models.CharField(_('faculty name'), max_length=255)
    faculty_code = models.CharField(_('faculty code'), max_length=50, blank=True)
    description = models.TextField(_('description'), blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'school_faculties'
        verbose_name = _('school faculty')
        verbose_name_plural = _('school faculties')
        unique_together = [['school', 'faculty_code']]
        indexes = [
            models.Index(fields=['school']),
        ]
        ordering = ['faculty_name']

    def __str__(self):
        return f"{self.faculty_name} - {self.school.school_name}"


class Specialization(models.Model):
    """Specializations/Majors within faculties"""

    id = models.AutoField(primary_key=True)
    faculty = models.ForeignKey(
        SchoolFaculty,
        on_delete=models.CASCADE,
        related_name='specializations'
    )
    specialization_name = models.CharField(_('specialization name'), max_length=255)
    specialization_code = models.CharField(_('specialization code'), max_length=50, blank=True)
    description = models.TextField(_('description'), blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'specializations'
        verbose_name = _('specialization')
        verbose_name_plural = _('specializations')
        unique_together = [['faculty', 'specialization_code']]
        indexes = [
            models.Index(fields=['faculty']),
        ]
        ordering = ['specialization_name']

    def __str__(self):
        return f"{self.specialization_name} - {self.faculty.faculty_name}"
'''

# Agent models (CRITICAL - with commission rate population)
AGENT_MODELS = '''"""
Agent models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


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
    agent_code = models.CharField(_('agent code'), max_length=20, unique=True)
    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    tier_level = models.IntegerField(_('tier level'), default=1)
    referral_link_slug = models.SlugField(_('referral link slug'), max_length=100, unique=True)

    # Payment Information (encrypted in production)
    payment_email = models.EmailField(_('payment email'), blank=True)
    payment_method = models.CharField(_('payment method'), max_length=50, blank=True)
    bank_account_info_encrypted = models.TextField(_('bank account info'), blank=True)
    paypal_email = models.EmailField(_('PayPal email'), blank=True)
    stripe_account_id = models.CharField(_('Stripe account ID'), max_length=255, blank=True)

    # Tax & Compliance
    tax_id = models.CharField(_('tax ID'), max_length=50, blank=True)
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
            models.Index(fields=['status']),
            models.Index(fields=['agent_code']),
            models.Index(fields=['referral_link_slug']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.agent_code} - {self.user.get_full_name()}"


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
'''

# Write all models
def write_model_file(filename, content):
    with open(filename, 'w') as f:
        f.write(content)
    print(f"Created: {filename}")

if __name__ == '__main__':
    base_dir = os.path.dirname(os.path.abspath(__file__))

    write_model_file(os.path.join(base_dir, 'apps/geography/models.py'), GEOGRAPHY_MODELS)
    write_model_file(os.path.join(base_dir, 'apps/schools/models.py'), SCHOOLS_MODELS)
    write_model_file(os.path.join(base_dir, 'apps/agents/models.py'), AGENT_MODELS)

    print("\nAll model files created successfully!")
    print("Run: python manage.py makemigrations")
