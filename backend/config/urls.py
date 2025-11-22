"""
URL configuration for ReAnalytics & Consulting project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Django Admin
    path('admin/', admin.site.urls),

    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # API v1 endpoints
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/agents/', include('apps.agents.urls')),
    path('api/v1/customers/', include('apps.customers.urls')),
    path('api/v1/schools/', include('apps.schools.urls')),
    path('api/v1/geography/', include('apps.geography.urls')),
    path('api/v1/products/', include('apps.products.urls')),
    path('api/v1/subscriptions/', include('apps.subscriptions.urls')),
    path('api/v1/transactions/', include('apps.transactions.urls')),
    path('api/v1/commissions/', include('apps.commissions.urls')),
    path('api/v1/payments/', include('apps.payments.urls')),
    path('api/v1/referrals/', include('apps.referrals.urls')),
    path('api/v1/testimonials/', include('apps.testimonials.urls')),
    path('api/v1/reports/', include('apps.reports.urls')),
    path('api/v1/quickbooks/', include('apps.quickbooks.urls')),
    path('api/v1/audit/', include('apps.audit.urls')),
    path('api/v1/core/', include('apps.core.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Customize admin site
admin.site.site_header = "ReAnalytics & Consulting Administration"
admin.site.site_title = "ReAnalytics Admin"
admin.site.index_title = "Welcome to ReAnalytics Administration"
