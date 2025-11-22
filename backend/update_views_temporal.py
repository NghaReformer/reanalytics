#!/usr/bin/env python
"""
Temporal script to update all views with filterset_class, search_fields, and ordering_fields
"""

import os
import re

# Define updates for each app
VIEW_UPDATES = {
    'agents': {
        'imports': "from .filters import AgentFilter, AgentRelationshipFilter",
        'updates': [
            {
                'old': "filterset_fields = ['status', 'verification_status', 'tier_level']",
                'new': "filterset_class = AgentFilter"
            },
            {
                'old': "search_fields = ['agent_code', 'user__email', 'user__first_name', 'user__last_name']",
                'new': "search_fields = ['agent_code', 'email', 'first_name', 'last_name', 'phone', 'referral_link_slug']"
            },
            {
                'old': "ordering_fields = ['created_at', 'agent_code', 'tier_level']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'agent_code', 'tier_level', 'verified_at', 'approved_at']"
            }
        ]
    },
    'commissions': {
        'imports': "from .filters import CommissionFilter, CommissionPaymentFilter, CommissionConfigGlobalFilter, CommissionConfigAgentFilter",
        'updates': [
            {
                'old': "filterset_fields = ['agent', 'transaction', 'status', 'level']",
                'new': "filterset_class = CommissionFilter"
            },
            {
                'old': "search_fields = ['agent__agent_code']",
                'new': "search_fields = ['agent__agent_code', 'transaction__transaction_number']"
            },
            {
                'old': "ordering_fields = ['created_at', 'commission_amount', 'level']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'commission_amount', 'level', 'paid_at', 'approved_at']"
            }
        ]
    },
    'products': {
        'imports': "from .filters import ProductFilter, ProductCategoryFilter",
        'updates': [
            {
                'old': "filterset_fields = ['category', 'product_type', 'status']",
                'new': "filterset_class = ProductFilter"
            },
            {
                'old': "search_fields = ['name', 'description']",
                'new': "search_fields = ['name', 'slug', 'description', 'certification_provider', 'certification_code']"
            },
            {
                'old': "ordering_fields = ['created_at', 'name']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'name', 'duration_days']"
            }
        ]
    },
    'subscriptions': {
        'imports': "from .filters import SubscriptionFilter",
        'updates': [
            {
                'old': "filterset_fields = ['customer', 'product', 'status', 'billing_period']",
                'new': "filterset_class = SubscriptionFilter"
            },
            {
                'old': "search_fields = ['subscription_number', 'customer__first_name', 'customer__last_name']",
                'new': "search_fields = ['subscription_number', 'customer__first_name', 'customer__last_name', 'customer__email']"
            },
            {
                'old': "ordering_fields = ['created_at', 'start_date', 'end_date']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'start_date', 'end_date', 'next_billing_date', 'price']"
            }
        ]
    },
    'users': {
        'imports': "from .filters import UserFilter, RoleFilter",
        'updates': [
            {
                'old': "filterset_fields = ['is_active', 'is_staff', 'is_verified']",
                'new': "filterset_class = UserFilter"
            },
            {
                'old': "search_fields = ['email', 'first_name', 'last_name']",
                'new': "search_fields = ['email', 'first_name', 'last_name', 'phone']"
            },
            {
                'old': "ordering_fields = ['created_at', 'email', 'last_login']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'email', 'last_login', 'email_verified_at']"
            }
        ]
    },
    'schools': {
        'imports': "from .filters import SchoolFilter, SchoolFacultyFilter, SpecializationFilter",
        'updates': [
            {
                'old': "filterset_fields = ['country', 'school_type', 'is_active']",
                'new': "filterset_class = SchoolFilter"
            },
            {
                'old': "search_fields = ['school_name', 'school_code']",
                'new': "search_fields = ['school_name', 'school_code', 'city', 'email', 'phone']"
            },
            {
                'old': "ordering_fields = ['created_at', 'school_name']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'school_name', 'school_code']"
            }
        ]
    },
    'geography': {
        'imports': "from .filters import CountryFilter, RegionFilter",
        'updates': [
            {
                'old': "filterset_fields = ['is_active']",
                'new': "filterset_class = CountryFilter"
            },
            {
                'old': "search_fields = ['country_name', 'country_code']",
                'new': "search_fields = ['country_name', 'country_code', 'region']"
            },
            {
                'old': "ordering_fields = ['country_name']",
                'new': "ordering_fields = ['country_name', 'country_code', 'created_at']"
            }
        ]
    },
    'testimonials': {
        'imports': "from .filters import TestimonialFilter",
        'updates': [
            {
                'old': "filterset_fields = ['customer', 'product', 'status', 'is_featured']",
                'new': "filterset_class = TestimonialFilter"
            },
            {
                'old': "search_fields = ['testimonial_number', 'customer__first_name', 'customer__last_name']",
                'new': "search_fields = ['testimonial_number', 'customer__first_name', 'customer__last_name', 'testimonial_text']"
            },
            {
                'old': "ordering_fields = ['created_at', 'rating']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'rating', 'published_at', 'approved_at']"
            }
        ]
    },
    'referrals': {
        'imports': "from .filters import ReferralClickFilter, ReferralConversionFilter",
        'updates': [
            {
                'old': "filterset_fields = ['agent', 'status', 'device_type']",
                'new': "filterset_class = ReferralClickFilter"
            },
            {
                'old': "search_fields = ['click_id', 'ip_address']",
                'new': "search_fields = ['click_id', 'ip_address', 'browser', 'os', 'city', 'utm_source', 'utm_campaign']"
            },
            {
                'old': "ordering_fields = ['created_at', 'converted_at']",
                'new': "ordering_fields = ['created_at', 'updated_at', 'converted_at', 'expires_at']"
            }
        ]
    },
    'reports': {
        'imports': "from .filters import FactAgentPerformanceDailyFilter",
        'updates': [
            {
                'old': "filterset_fields = ['agent', 'date', 'year', 'month']",
                'new': "filterset_class = FactAgentPerformanceDailyFilter"
            },
            {
                'old': "search_fields = ['agent__agent_code', 'agent_code']",
                'new': "search_fields = ['agent__agent_code', 'agent_code']"
            },
            {
                'old': "ordering_fields = ['date', 'total_sales', 'total_commissions']",
                'new': "ordering_fields = ['date', 'created_at', 'updated_at', 'total_sales', 'total_commissions', 'sales_count']"
            }
        ]
    }
}

def update_views_file(app_name, base_path='/mnt/d/scripts_path/reanalytics/backend/apps'):
    views_path = os.path.join(base_path, app_name, 'views.py')

    if not os.path.exists(views_path):
        print(f"Skipping {app_name}: views.py not found")
        return False

    try:
        with open(views_path, 'r', encoding='utf-8') as f:
            content = f.read()

        config = VIEW_UPDATES.get(app_name)
        if not config:
            print(f"Skipping {app_name}: no update configuration")
            return False

        # Add import statement
        import_line = config['imports']

        # Find the last import from .something or from apps.
        # Insert the filter import after it
        import_pattern = r'(from \.(?:models|serializers|permissions)[^\n]*\n)'
        matches = list(re.finditer(import_pattern, content))

        if matches:
            last_match = matches[-1]
            insert_pos = last_match.end()

            # Check if filter import already exists
            if import_line not in content:
                content = content[:insert_pos] + import_line + '\n' + content[insert_pos:]

        # Apply all updates
        for update in config['updates']:
            old = update['old']
            new = update['new']
            if old in content:
                content = content.replace(old, new)
                print(f"  Updated: {old[:50]}...")
            else:
                print(f"  Warning: Pattern not found: {old[:50]}...")

        # Write back
        with open(views_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"Successfully updated {app_name}/views.py")
        return True

    except Exception as e:
        print(f"Error updating {app_name}/views.py: {e}")
        return False

def main():
    print("Updating view files with filterset_class and enhanced search/ordering...\n")

    success_count = 0
    for app_name in VIEW_UPDATES.keys():
        print(f"\nProcessing {app_name}:")
        if update_views_file(app_name):
            success_count += 1

    print(f"\n\nCompleted: {success_count}/{len(VIEW_UPDATES)} apps updated successfully")

if __name__ == '__main__':
    main()
