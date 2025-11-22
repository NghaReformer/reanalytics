#!/bin/bash

# Subscription models
cat > apps/subscriptions/models.py << 'SUBEOF'
from django.db import models

class Subscription(models.Model):
    """Subscription model - placeholder for now"""
    pass
SUBEOF

# Commission models
cat > apps/commissions/models.py << 'COMEOF'
from django.db import models

class CommissionConfigGlobal(models.Model):
    """Global commission config - placeholder"""
    pass

class CommissionConfigAgent(models.Model):
    """Agent-specific commission config - placeholder"""
    pass

class Commission(models.Model):
    """Commission model - placeholder"""
    pass

class CommissionPayment(models.Model):
    """Commission payment - placeholder"""
    pass
COMEOF

# Referral models
cat > apps/referrals/models.py << 'REFEOF'
from django.db import models

class ReferralClick(models.Model):
    """Referral click tracking - placeholder"""
    pass
REFEOF

# Testimonial models
cat > apps/testimonials/models.py << 'TESEOF'
from django.db import models

class Testimonial(models.Model):
    """Testimonial model - placeholder"""
    pass
TESEOF

# Report models
cat > apps/reports/models.py << 'REPEOF'
from django.db import models

class FactAgentPerformanceDaily(models.Model):
    """Agent performance facts - placeholder"""
    pass
REPEOF

# QuickBooks models
cat > apps/quickbooks/models.py << 'QBEOF'
from django.db import models

class QuickBooksConnection(models.Model):
    """QuickBooks connection - placeholder"""
    pass
QBEOF

# Core models
cat > apps/core/models.py << 'COREEOF'
from django.db import models

class SystemBranding(models.Model):
    """System branding configuration - placeholder"""
    pass

class SystemConfig(models.Model):
    """System configuration - placeholder"""
    pass
COREEOF

echo "Created placeholder models"

# Create basic URL patterns for all apps
for app in users agents customers schools geography products subscriptions transactions commissions referrals testimonials reports quickbooks core; do
cat > apps/$app/urls.py << 'URLEOF'
from django.urls import path
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
# ViewSets will be registered here

urlpatterns = router.urls
URLEOF
done

echo "Created URL patterns"

# Create empty migrations directories
for app in users agents customers schools geography products subscriptions transactions commissions referrals testimonials reports quickbooks core; do
    mkdir -p apps/$app/migrations
    touch apps/$app/migrations/__init__.py
done

echo "Created migrations directories"
