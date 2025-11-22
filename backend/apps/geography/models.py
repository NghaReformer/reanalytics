"""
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
