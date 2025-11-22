#!/usr/bin/env python3
"""
Comprehensive API Testing Script for ReAnalytics Backend
Tests all endpoints with proper authentication and business logic validation
"""

import requests
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import time

# Configuration
BASE_URL = "http://localhost:7000"
ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzYzNzkzNzk0LCJpYXQiOjE3NjM3OTAxOTQsImp0aSI6Ijg3MGMwMzBjMjBhZDRlOGQ4ODM0NzkyNDMyZjUwMzE1IiwidXNlcl9pZCI6IjU0MTg5Nzc5LWM0NWEtNGVmYS05ZWMyLWMyMDFiY2U4Y2U4NyIsImVtYWlsIjoibmdoYUByZWFuYWx5dGljcy5jb20iLCJmaXJzdF9uYW1lIjoiTmdoYSIsImxhc3RfbmFtZSI6Ik5kemUgTWJ1aCIsImlzX3N0YWZmIjp0cnVlLCJyb2xlcyI6W119.DAxvdrAaRDv5xCZ8671lrscldPmCHEF7u_z1OPYNwyg"

HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

@dataclass
class TestResult:
    """Store test results for an endpoint"""
    endpoint: str
    method: str
    status_code: int
    success: bool
    response_time: float
    response_body: Any = None
    error_message: str = ""
    test_notes: str = ""

@dataclass
class TestReport:
    """Comprehensive test report"""
    results: List[TestResult] = field(default_factory=list)
    created_resources: Dict[str, str] = field(default_factory=dict)
    start_time: datetime = field(default_factory=datetime.now)

    def add_result(self, result: TestResult):
        self.results.append(result)

    def get_summary(self) -> Dict:
        total = len(self.results)
        successful = sum(1 for r in self.results if r.success)
        failed = total - successful

        by_status = defaultdict(int)
        for r in self.results:
            by_status[r.status_code] += 1

        avg_response_time = sum(r.response_time for r in self.results) / total if total > 0 else 0

        return {
            "total_tests": total,
            "successful": successful,
            "failed": failed,
            "success_rate": f"{(successful/total*100):.1f}%" if total > 0 else "0%",
            "by_status_code": dict(by_status),
            "average_response_time_ms": f"{avg_response_time*1000:.2f}",
            "duration_seconds": (datetime.now() - self.start_time).total_seconds()
        }

    def print_summary(self):
        summary = self.get_summary()
        print("\n" + "="*80)
        print("API TEST SUMMARY")
        print("="*80)
        print(f"Total Tests: {summary['total_tests']}")
        print(f"Successful: {summary['successful']}")
        print(f"Failed: {summary['failed']}")
        print(f"Success Rate: {summary['success_rate']}")
        print(f"Average Response Time: {summary['average_response_time_ms']} ms")
        print(f"Total Duration: {summary['duration_seconds']:.2f} seconds")
        print("\nBy Status Code:")
        for code, count in sorted(summary['by_status_code'].items()):
            print(f"  {code}: {count}")
        print("="*80)

class APITester:
    """Main API testing class"""

    def __init__(self):
        self.report = TestReport()
        self.base_url = BASE_URL
        self.headers = HEADERS.copy()

    def test_endpoint(self, method: str, endpoint: str, data: Optional[Dict] = None,
                     expected_status: int = 200, notes: str = "") -> TestResult:
        """Test a single endpoint"""
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()

        try:
            if method == "GET":
                response = requests.get(url, headers=self.headers, timeout=10)
            elif method == "POST":
                response = requests.post(url, headers=self.headers, json=data, timeout=10)
            elif method == "PUT":
                response = requests.put(url, headers=self.headers, json=data, timeout=10)
            elif method == "PATCH":
                response = requests.patch(url, headers=self.headers, json=data, timeout=10)
            elif method == "DELETE":
                response = requests.delete(url, headers=self.headers, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")

            response_time = time.time() - start_time

            # Parse response
            try:
                response_body = response.json()
            except:
                response_body = response.text

            # Determine success
            success = response.status_code == expected_status
            error_msg = "" if success else f"Expected {expected_status}, got {response.status_code}"

            result = TestResult(
                endpoint=endpoint,
                method=method,
                status_code=response.status_code,
                success=success,
                response_time=response_time,
                response_body=response_body,
                error_message=error_msg,
                test_notes=notes
            )

            self.report.add_result(result)
            return result

        except Exception as e:
            response_time = time.time() - start_time
            result = TestResult(
                endpoint=endpoint,
                method=method,
                status_code=0,
                success=False,
                response_time=response_time,
                error_message=str(e),
                test_notes=notes
            )
            self.report.add_result(result)
            return result

    def run_health_checks(self):
        """Test health check endpoints"""
        print("\n>>> Testing Health Check Endpoints...")
        self.test_endpoint("GET", "/api/v1/core/health/", notes="Health check")
        self.test_endpoint("GET", "/api/v1/core/live/", notes="Liveness probe")
        self.test_endpoint("GET", "/api/v1/core/ready/", notes="Readiness probe")

    def run_auth_tests(self):
        """Test authentication endpoints"""
        print("\n>>> Testing Authentication Endpoints...")
        self.test_endpoint("GET", "/api/v1/auth/users/me/", notes="Current user profile")
        self.test_endpoint("GET", "/api/v1/auth/users/", notes="List all users")
        self.test_endpoint("GET", "/api/v1/auth/roles/", notes="List roles")
        self.test_endpoint("GET", "/api/v1/auth/user-roles/", notes="List user-role assignments")

    def run_agent_tests(self):
        """Test agent endpoints"""
        print("\n>>> Testing Agent Endpoints...")

        # List agents
        result = self.test_endpoint("GET", "/api/v1/agents/agents/", notes="List all agents")

        # Dashboard
        self.test_endpoint("GET", "/api/v1/agents/agents/dashboard/", notes="Agent dashboard")

        # Current agent
        self.test_endpoint("GET", "/api/v1/agents/agents/me/", notes="Current agent profile")

        # Agent relationships
        self.test_endpoint("GET", "/api/v1/agents/agent-relationships/", notes="List agent relationships")

        # Create an agent
        agent_data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": f"agent_{int(time.time())}@test.com",
            "phone": "+1234567890",
            "address": "123 Test St",
            "city": "Test City",
            "postal_code": "12345",
            "tier_level": "bronze",
            "tax_id": "123-45-6789",
            "tax_country": "US"
        }

        result = self.test_endpoint("POST", "/api/v1/agents/agents/",
                                    data=agent_data, expected_status=201,
                                    notes="Create new agent")

        if result.success and isinstance(result.response_body, dict):
            agent_id = result.response_body.get('id')
            if agent_id:
                self.report.created_resources['agent'] = agent_id

                # Test agent detail endpoints
                self.test_endpoint("GET", f"/api/v1/agents/agents/{agent_id}/",
                                 notes="Get agent details")
                self.test_endpoint("GET", f"/api/v1/agents/agents/{agent_id}/downline/",
                                 notes="Get agent downline")
                self.test_endpoint("GET", f"/api/v1/agents/agents/{agent_id}/upline/",
                                 notes="Get agent upline")
                self.test_endpoint("GET", f"/api/v1/agents/agents/{agent_id}/generate_referral_link/",
                                 notes="Generate referral link")

                # Test agent actions
                self.test_endpoint("POST", f"/api/v1/agents/agents/{agent_id}/verify/",
                                 data={}, notes="Verify agent")
                self.test_endpoint("POST", f"/api/v1/agents/agents/{agent_id}/approve/",
                                 data={}, notes="Approve agent")

    def run_customer_tests(self):
        """Test customer endpoints"""
        print("\n>>> Testing Customer Endpoints...")

        # List customers
        self.test_endpoint("GET", "/api/v1/customers/customers/", notes="List all customers")
        self.test_endpoint("GET", "/api/v1/customers/customers/stats/", notes="Customer statistics")
        self.test_endpoint("GET", "/api/v1/customers/customers/by_agent/", notes="Customers by agent")

        # Create a customer
        customer_data = {
            "first_name": "Jane",
            "last_name": "Smith",
            "email": f"customer_{int(time.time())}@test.com",
            "phone": "+1987654321",
            "address": "456 Customer Ave",
            "city": "Customer City",
            "postal_code": "54321"
        }

        result = self.test_endpoint("POST", "/api/v1/customers/customers/",
                                    data=customer_data, expected_status=201,
                                    notes="Create new customer")

        if result.success and isinstance(result.response_body, dict):
            customer_id = result.response_body.get('id')
            if customer_id:
                self.report.created_resources['customer'] = customer_id

                # Test customer detail endpoints
                self.test_endpoint("GET", f"/api/v1/customers/customers/{customer_id}/",
                                 notes="Get customer details")

        # Customer locations
        self.test_endpoint("GET", "/api/v1/customers/customer-locations/",
                         notes="List customer locations")

        # Customer satisfaction
        self.test_endpoint("GET", "/api/v1/customers/customer-satisfaction/",
                         notes="List customer satisfaction surveys")

    def run_product_tests(self):
        """Test product endpoints"""
        print("\n>>> Testing Product Endpoints...")

        # Product categories
        self.test_endpoint("GET", "/api/v1/products/product-categories/",
                         notes="List product categories")

        # Create category
        category_data = {
            "name": f"Test Category {int(time.time())}",
            "description": "Test category for API testing"
        }

        result = self.test_endpoint("POST", "/api/v1/products/product-categories/",
                                    data=category_data, expected_status=201,
                                    notes="Create product category")

        category_id = None
        if result.success and isinstance(result.response_body, dict):
            category_id = result.response_body.get('id')
            self.report.created_resources['category'] = category_id

        # Products
        self.test_endpoint("GET", "/api/v1/products/products/", notes="List all products")
        self.test_endpoint("GET", "/api/v1/products/products/active/", notes="List active products")

        # Create product
        if category_id:
            product_data = {
                "name": f"Test Product {int(time.time())}",
                "description": "Test product for API testing",
                "category": category_id,
                "is_active": True,
                "is_subscription": True
            }

            result = self.test_endpoint("POST", "/api/v1/products/products/",
                                        data=product_data, expected_status=201,
                                        notes="Create product")

            if result.success and isinstance(result.response_body, dict):
                product_id = result.response_body.get('id')
                self.report.created_resources['product'] = product_id

                # Test product detail
                self.test_endpoint("GET", f"/api/v1/products/products/{product_id}/",
                                 notes="Get product details")

        # Product prices
        self.test_endpoint("GET", "/api/v1/products/product-prices/", notes="List product prices")
        self.test_endpoint("GET", "/api/v1/products/product-prices/current/",
                         notes="Get current prices")

    def run_subscription_tests(self):
        """Test subscription endpoints"""
        print("\n>>> Testing Subscription Endpoints...")

        # List subscriptions - This was returning 500 error
        self.test_endpoint("GET", "/api/v1/subscriptions/", notes="List all subscriptions")
        self.test_endpoint("GET", "/api/v1/subscriptions/global_statistics/",
                         notes="Global subscription statistics")

        # Create subscription if we have customer and product
        customer_id = self.report.created_resources.get('customer')
        product_id = self.report.created_resources.get('product')
        agent_id = self.report.created_resources.get('agent')

        if customer_id and product_id:
            subscription_data = {
                "customer": customer_id,
                "product": product_id,
                "start_date": datetime.now().isoformat(),
                "billing_cycle": "monthly",
                "amount": "99.99",
                "status": "active"
            }

            if agent_id:
                subscription_data["agent"] = agent_id

            result = self.test_endpoint("POST", "/api/v1/subscriptions/",
                                        data=subscription_data, expected_status=201,
                                        notes="Create subscription")

            if result.success and isinstance(result.response_body, dict):
                subscription_id = result.response_body.get('id')
                self.report.created_resources['subscription'] = subscription_id

                # Test subscription detail endpoints
                self.test_endpoint("GET", f"/api/v1/subscriptions/{subscription_id}/",
                                 notes="Get subscription details")
                self.test_endpoint("GET", f"/api/v1/subscriptions/{subscription_id}/statistics/",
                                 notes="Subscription statistics")
                self.test_endpoint("GET", f"/api/v1/subscriptions/{subscription_id}/events/",
                                 notes="Subscription events")

    def run_transaction_tests(self):
        """Test transaction endpoints"""
        print("\n>>> Testing Transaction Endpoints...")

        # List transactions
        self.test_endpoint("GET", "/api/v1/transactions/transactions/",
                         notes="List all transactions")
        self.test_endpoint("GET", "/api/v1/transactions/transactions/stats/",
                         notes="Transaction statistics")

        # Create transaction if we have customer and product
        customer_id = self.report.created_resources.get('customer')
        product_id = self.report.created_resources.get('product')
        agent_id = self.report.created_resources.get('agent')

        if customer_id and product_id:
            transaction_data = {
                "customer": customer_id,
                "product": product_id,
                "amount": "99.99",
                "transaction_type": "sale",
                "status": "completed"
            }

            if agent_id:
                transaction_data["agent"] = agent_id

            result = self.test_endpoint("POST", "/api/v1/transactions/transactions/",
                                        data=transaction_data, expected_status=201,
                                        notes="Create transaction")

            if result.success and isinstance(result.response_body, dict):
                transaction_id = result.response_body.get('id')
                self.report.created_resources['transaction'] = transaction_id

                # Test transaction detail
                self.test_endpoint("GET", f"/api/v1/transactions/transactions/{transaction_id}/",
                                 notes="Get transaction details")

                # Test commission calculation - key business logic!
                self.test_endpoint("POST",
                                 f"/api/v1/transactions/transactions/{transaction_id}/calculate_commissions/",
                                 data={}, notes="Calculate commissions for transaction")

    def run_commission_tests(self):
        """Test commission endpoints"""
        print("\n>>> Testing Commission Endpoints...")

        # Commission config
        self.test_endpoint("GET", "/api/v1/commissions/commission-config-global/",
                         notes="List global commission configs")
        self.test_endpoint("GET", "/api/v1/commissions/commission-config-global/current/",
                         notes="Get current global config")
        self.test_endpoint("GET", "/api/v1/commissions/commission-config-agent/",
                         notes="List agent commission configs")

        # Commissions
        self.test_endpoint("GET", "/api/v1/commissions/commissions/",
                         notes="List all commissions")
        self.test_endpoint("GET", "/api/v1/commissions/commissions/stats/",
                         notes="Commission statistics")
        self.test_endpoint("GET", "/api/v1/commissions/commissions/my_earnings/",
                         notes="My earnings")

        # Commission payments
        self.test_endpoint("GET", "/api/v1/commissions/commission-payments/",
                         notes="List commission payments")
        self.test_endpoint("GET", "/api/v1/commissions/commission-payments/by_agent/",
                         notes="Payments by agent")

    def run_payment_tests(self):
        """Test payment endpoints"""
        print("\n>>> Testing Payment Endpoints...")

        # Stripe payments
        self.test_endpoint("GET", "/api/v1/payments/stripe/payments/",
                         notes="List Stripe payments")
        self.test_endpoint("GET", "/api/v1/payments/stripe/payments/payment_methods/",
                         notes="List payment methods")

        # Stripe subscriptions
        self.test_endpoint("GET", "/api/v1/payments/stripe/subscriptions/",
                         notes="List Stripe subscriptions")

        # Stripe payouts
        self.test_endpoint("GET", "/api/v1/payments/stripe/payouts/",
                         notes="List Stripe payouts")

        # Webhook events
        self.test_endpoint("GET", "/api/v1/payments/stripe/webhook-events/",
                         notes="List webhook events")

    def run_audit_tests(self):
        """Test audit endpoints"""
        print("\n>>> Testing Audit Endpoints...")

        # Audit logs
        self.test_endpoint("GET", "/api/v1/audit/logs/", notes="List audit logs")
        self.test_endpoint("GET", "/api/v1/audit/logs/my_activity/",
                         notes="My activity logs")
        self.test_endpoint("GET", "/api/v1/audit/logs/security_events/",
                         notes="Security events")
        self.test_endpoint("GET", "/api/v1/audit/logs/failed_actions/",
                         notes="Failed actions")
        self.test_endpoint("GET", "/api/v1/audit/logs/unreviewed_critical/",
                         notes="Unreviewed critical events")

        # Analytics
        self.test_endpoint("GET", "/api/v1/audit/analytics/", notes="Audit analytics")

        # Data access
        self.test_endpoint("GET", "/api/v1/audit/data-access/", notes="Data access logs")
        self.test_endpoint("GET", "/api/v1/audit/data-access/my_access/",
                         notes="My data access")

    def run_core_tests(self):
        """Test core configuration endpoints"""
        print("\n>>> Testing Core Configuration Endpoints...")

        # Branding
        self.test_endpoint("GET", "/api/v1/core/branding/", notes="Branding config")
        self.test_endpoint("GET", "/api/v1/core/branding/public/",
                         notes="Public branding config")

        # Config
        self.test_endpoint("GET", "/api/v1/core/config/", notes="System config")
        self.test_endpoint("GET", "/api/v1/core/config/public/", notes="Public config")
        self.test_endpoint("GET", "/api/v1/core/config/commission-rates/",
                         notes="Commission rates config")

    def run_all_tests(self):
        """Run all test suites"""
        print("Starting comprehensive API tests...")
        print(f"Base URL: {self.base_url}")
        print(f"Started at: {datetime.now().isoformat()}")

        # Run test suites in order
        self.run_health_checks()
        self.run_auth_tests()
        self.run_core_tests()
        self.run_agent_tests()
        self.run_customer_tests()
        self.run_product_tests()
        self.run_subscription_tests()
        self.run_transaction_tests()
        self.run_commission_tests()
        self.run_payment_tests()
        self.run_audit_tests()

        # Print summary
        self.report.print_summary()

        # Return report
        return self.report

    def generate_detailed_report(self, filename: str = "api_test_report.json"):
        """Generate detailed JSON report"""
        report_data = {
            "summary": self.report.get_summary(),
            "created_resources": self.report.created_resources,
            "test_results": [
                {
                    "endpoint": r.endpoint,
                    "method": r.method,
                    "status_code": r.status_code,
                    "success": r.success,
                    "response_time_ms": f"{r.response_time * 1000:.2f}",
                    "error_message": r.error_message,
                    "notes": r.test_notes,
                    "response_preview": str(r.response_body)[:200] if r.response_body else None
                }
                for r in self.report.results
            ]
        }

        with open(filename, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)

        print(f"\nDetailed report saved to: {filename}")
        return filename

    def print_failed_tests(self):
        """Print details of failed tests"""
        failed = [r for r in self.report.results if not r.success]

        if not failed:
            print("\nNo failed tests!")
            return

        print("\n" + "="*80)
        print("FAILED TESTS DETAILS")
        print("="*80)

        for r in failed:
            print(f"\n{r.method} {r.endpoint}")
            print(f"Status Code: {r.status_code}")
            print(f"Error: {r.error_message}")
            if r.test_notes:
                print(f"Notes: {r.test_notes}")
            if r.response_body:
                print(f"Response: {json.dumps(r.response_body, indent=2)[:500]}")
            print("-" * 80)

    def print_successful_endpoints(self):
        """Print all successful endpoints"""
        successful = [r for r in self.report.results if r.success]

        print("\n" + "="*80)
        print("SUCCESSFUL ENDPOINTS")
        print("="*80)

        for r in successful:
            print(f"{r.method:6} {r.endpoint:60} [{r.status_code}] {r.response_time*1000:.0f}ms")

def main():
    """Main test runner"""
    tester = APITester()

    # Run all tests
    tester.run_all_tests()

    # Print detailed results
    tester.print_successful_endpoints()
    tester.print_failed_tests()

    # Generate JSON report
    report_file = f"/mnt/d/scripts_path/reanalytics/backend/api_test_report_{int(time.time())}.json"
    tester.generate_detailed_report(report_file)

    # Print created resources
    print("\n" + "="*80)
    print("CREATED TEST RESOURCES")
    print("="*80)
    for resource_type, resource_id in tester.report.created_resources.items():
        print(f"{resource_type}: {resource_id}")

    return 0 if all(r.success for r in tester.report.results) else 1

if __name__ == "__main__":
    sys.exit(main())
