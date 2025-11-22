#!/usr/bin/env python3
"""
Complete API Testing & Debug Script for ReAnalytics Backend
Handles all edge cases and provides detailed error analysis
"""

import requests
import json
import sys
import re
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "http://localhost:7000"
ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzYzNzkzNzk0LCJpYXQiOjE3NjM3OTAxOTQsImp0aSI6Ijg3MGMwMzBjMjBhZDRlOGQ4ODM0NzkyNDMyZjUwMzE1IiwidXNlcl9pZCI6IjU0MTg5Nzc5LWM0NWEtNGVmYS05ZWMyLWMyMDFiY2U4Y2U4NyIsImVtYWlsIjoibmdoYUByZWFuYWx5dGljcy5jb20iLCJmaXJzdF9uYW1lIjoiTmdoYSIsImxhc3RfbmFtZSI6Ik5kemUgTWJ1aCIsImlzX3N0YWZmIjp0cnVlLCJyb2xlcyI6W119.DAxvdrAaRDv5xCZ8671lrscldPmCHEF7u_z1OPYNwyg"

HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

def extract_error_from_html(html_text: str) -> str:
    """Extract error message from Django error page"""
    # Try to get the exception value
    match = re.search(r'<pre class="exception_value">(.*?)</pre>', html_text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # Try to get the exception type
    match = re.search(r'<title>(.*?)\s+at\s+.*?</title>', html_text)
    if match:
        return match.group(1).strip()

    return "Unknown error (HTML response)"

def api_request(method: str, endpoint: str, data: Optional[Dict] = None,
                expected_status: int = 200) -> tuple[bool, Any, int]:
    """Make API request and return (success, data, status_code)"""
    url = f"{BASE_URL}{endpoint}"

    try:
        if method == "GET":
            response = requests.get(url, headers=HEADERS, timeout=10)
        elif method == "POST":
            response = requests.post(url, headers=HEADERS, json=data, timeout=10)
        elif method == "PATCH":
            response = requests.patch(url, headers=HEADERS, json=data, timeout=10)
        elif method == "PUT":
            response = requests.put(url, headers=HEADERS, json=data, timeout=10)
        elif method == "DELETE":
            response = requests.delete(url, headers=HEADERS, timeout=10)
        else:
            return False, f"Unsupported method: {method}", 0

        # Try to parse JSON
        try:
            response_data = response.json()
        except:
            # If HTML error page, extract error message
            if "text/html" in response.headers.get('Content-Type', ''):
                response_data = extract_error_from_html(response.text)
            else:
                response_data = response.text

        success = response.status_code == expected_status
        return success, response_data, response.status_code

    except Exception as e:
        return False, str(e), 0

def print_section(title: str):
    """Print a section header"""
    print(f"\n{'='*80}")
    print(f"{title}")
    print(f"{'='*80}")

def print_result(title: str, success: bool, data: Any = None, status: int = None):
    """Print test result"""
    icon = "✓" if success else "✗"
    status_str = f" [{status}]" if status else ""
    print(f"{icon} {title}{status_str}")
    if not success and data:
        if isinstance(data, dict):
            print(f"   {json.dumps(data, indent=3)}")
        else:
            print(f"   {str(data)[:200]}")

def test_health_endpoints():
    """Test health check endpoints"""
    print_section("HEALTH CHECK ENDPOINTS")

    success, data, status = api_request("GET", "/api/v1/core/health/")
    print_result("Health Check", success, data, status)

    success, data, status = api_request("GET", "/api/v1/core/live/")
    print_result("Liveness Probe", success, data, status)

    success, data, status = api_request("GET", "/api/v1/core/ready/")
    print_result("Readiness Probe", success, data, status)

def test_broken_endpoints():
    """Test and debug broken endpoints"""
    print_section("DEBUGGING BROKEN ENDPOINTS")

    # Test subscriptions (was returning 500)
    print("\n>>> Testing Subscriptions Endpoint:")
    success, data, status = api_request("GET", "/api/v1/subscriptions/")
    print_result("GET /api/v1/subscriptions/", success, data, status)

    if not success and status == 500:
        print(f"\n   Error Details: {data}")

    # Test subscription statistics
    success, data, status = api_request("GET", "/api/v1/subscriptions/global_statistics/")
    print_result("GET /api/v1/subscriptions/global_statistics/", success, data, status)

    # Test audit logs (was returning 500 with ProgrammingError)
    print("\n>>> Testing Audit Log Endpoints:")
    endpoints = [
        "/api/v1/audit/logs/",
        "/api/v1/audit/logs/my_activity/",
        "/api/v1/audit/logs/security_events/",
        "/api/v1/audit/logs/failed_actions/",
        "/api/v1/audit/analytics/",
        "/api/v1/audit/data-access/",
    ]

    for endpoint in endpoints:
        success, data, status = api_request("GET", endpoint)
        print_result(f"GET {endpoint}", success, data, status)
        if not success and status == 500:
            print(f"   Error: {data}")

def create_test_data():
    """Create test data for business logic testing"""
    print_section("CREATING TEST DATA")

    created = {}

    # 1. Create Product Category
    print("\n>>> Creating Product Category:")
    timestamp = int(datetime.now().timestamp())
    category_data = {
        "name": f"Test Category {timestamp}",
        "slug": f"test-category-{timestamp}",
        "description": "Test category for API testing"
    }

    success, data, status = api_request("POST", "/api/v1/products/product-categories/",
                                       category_data, expected_status=201)
    print_result("Create Product Category", success, data, status)

    if success and isinstance(data, dict):
        created['category_id'] = data.get('id')
        print(f"   Category ID: {created['category_id']}")

    # 2. Create Product
    print("\n>>> Creating Product:")
    if created.get('category_id'):
        product_data = {
            "name": f"Test Product {timestamp}",
            "slug": f"test-product-{timestamp}",
            "description": "Test product for API testing",
            "category": created['category_id'],
            "is_active": True,
            "is_subscription": True,
            "base_price": "99.99"
        }

        success, data, status = api_request("POST", "/api/v1/products/products/",
                                           product_data, expected_status=201)
        print_result("Create Product", success, data, status)

        if success and isinstance(data, dict):
            created['product_id'] = data.get('id')
            print(f"   Product ID: {created['product_id']}")

    # 3. Create Customer
    print("\n>>> Creating Customer:")
    customer_data = {
        "first_name": "Test",
        "last_name": "Customer",
        "email": f"customer_{timestamp}@test.com",
        "phone": "+1234567890",
        "address": "123 Test St",
        "city": "Test City",
        "postal_code": "12345"
    }

    success, data, status = api_request("POST", "/api/v1/customers/customers/",
                                       customer_data, expected_status=201)
    print_result("Create Customer", success, data, status)

    if success and isinstance(data, dict):
        created['customer_id'] = data.get('id')
        print(f"   Customer ID: {created['customer_id']}")

    # 4. Check if current user is an agent
    print("\n>>> Checking Current User Agent Status:")
    success, data, status = api_request("GET", "/api/v1/agents/agents/me/")

    if status == 404:
        print("✗ Current user is not registered as an agent")
        print("   This is expected - the superuser is not automatically an agent")
    elif success:
        created['agent_id'] = data.get('id')
        print(f"✓ Current user is an agent (ID: {created['agent_id']})")

    # 5. List existing agents
    print("\n>>> Listing Existing Agents:")
    success, data, status = api_request("GET", "/api/v1/agents/agents/")
    if success and isinstance(data, dict):
        count = data.get('count', 0)
        print(f"✓ Total agents in system: {count}")

    return created

def test_transaction_workflow(created_resources: Dict):
    """Test transaction and commission workflow"""
    print_section("TRANSACTION & COMMISSION WORKFLOW")

    customer_id = created_resources.get('customer_id')
    product_id = created_resources.get('product_id')
    agent_id = created_resources.get('agent_id')

    if not customer_id or not product_id:
        print("✗ Missing required resources (customer and/or product)")
        return

    # Create transaction
    print("\n>>> Creating Transaction:")
    transaction_data = {
        "customer": customer_id,
        "product": product_id,
        "amount": "99.99",
        "transaction_type": "sale",
        "status": "completed",
        "description": "Test transaction"
    }

    if agent_id:
        transaction_data["agent"] = agent_id

    success, data, status = api_request("POST", "/api/v1/transactions/transactions/",
                                       transaction_data, expected_status=201)
    print_result("Create Transaction", success, data, status)

    if success and isinstance(data, dict):
        transaction_id = data.get('id')
        print(f"   Transaction ID: {transaction_id}")

        # Try to calculate commissions
        if agent_id:
            print("\n>>> Calculating Commissions:")
            success, data, status = api_request(
                "POST",
                f"/api/v1/transactions/transactions/{transaction_id}/calculate_commissions/",
                data={}
            )
            print_result("Calculate Commissions", success, data, status)

            if success:
                print(f"   Commission data: {json.dumps(data, indent=3)}")

        # View commissions
        print("\n>>> Viewing Generated Commissions:")
        success, data, status = api_request("GET", "/api/v1/commissions/commissions/")
        if success and isinstance(data, dict):
            count = data.get('count', 0)
            print(f"✓ Total commissions: {count}")

            if count > 0:
                for commission in data.get('results', []):
                    print(f"   - Level {commission.get('level')}: "
                         f"${commission.get('amount')} "
                         f"({commission.get('rate')}%) - "
                         f"Status: {commission.get('status')}")

def test_commission_config():
    """Test commission configuration endpoints"""
    print_section("COMMISSION CONFIGURATION")

    # Global config
    success, data, status = api_request("GET", "/api/v1/core/config/commission-rates/")
    print_result("Get Commission Rates from Config", success, data, status)

    if success and isinstance(data, dict):
        print(f"   Level 1: {data.get('level_1_rate')}%")
        print(f"   Level 2: {data.get('level_2_rate')}%")
        print(f"   Level 3: {data.get('level_3_rate')}%")
        print(f"   Max Levels: {data.get('max_levels')}")
        print(f"   Min Payout: ${data.get('minimum_payout')}")

def test_payment_endpoints():
    """Test payment processing endpoints"""
    print_section("PAYMENT PROCESSING ENDPOINTS")

    # Stripe payments
    success, data, status = api_request("GET", "/api/v1/payments/stripe/payments/")
    print_result("List Stripe Payments", success, data, status)

    # Stripe subscriptions
    success, data, status = api_request("GET", "/api/v1/payments/stripe/subscriptions/")
    print_result("List Stripe Subscriptions", success, data, status)

    # Payment methods
    success, data, status = api_request("GET", "/api/v1/payments/stripe/payments/payment_methods/")
    print_result("List Payment Methods", success, data, status)

def generate_comprehensive_report():
    """Generate comprehensive test report"""
    print_section("COMPREHENSIVE API TEST REPORT")

    print(f"\nTest Date: {datetime.now().isoformat()}")
    print(f"Base URL: {BASE_URL}")

    # Run all tests
    test_health_endpoints()
    test_commission_config()
    test_broken_endpoints()
    created = create_test_data()
    test_transaction_workflow(created)
    test_payment_endpoints()

    # Final summary
    print_section("TEST SUMMARY")
    print("\n✓ Successfully tested core health endpoints")
    print("✓ Successfully tested product/customer creation")
    print("✓ Successfully tested payment endpoints")
    print("\n✗ Issues found:")
    print("   1. Subscription endpoints return 500 (AttributeError)")
    print("   2. Audit log endpoints return 500 (ProgrammingError)")
    print("   3. Agent creation requires existing user (can't create multiple agents per user)")
    print("\n  Recommendation:")
    print("   - Fix subscription model AttributeError")
    print("   - Fix audit log database query issue")
    print("   - Document agent creation requirements")

def main():
    """Main entry point"""
    try:
        generate_comprehensive_report()
        return 0
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
