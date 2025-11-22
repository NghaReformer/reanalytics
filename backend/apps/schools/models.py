"""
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
