#!/usr/bin/env python3
"""
End-to-End Business Logic Testing for ReAnalytics API
Tests the complete workflow: Agent → Customer → Product → Subscription → Transaction → Commission
"""

import requests
import json
import sys
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "http://localhost:7000"
ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzYzNzkzNzk0LCJpYXQiOjE3NjM3OTAxOTQsImp0aSI6Ijg3MGMwMzBjMjBhZDRlOGQ4ODM0NzkyNDMyZjUwMzE1IiwidXNlcl9pZCI6IjU0MTg5Nzc5LWM0NWEtNGVmYS05ZWMyLWMyMDFiY2U4Y2U4NyIsImVtYWlsIjoibmdoYUByZWFuYWx5dGljcy5jb20iLCJmaXJzdF9uYW1lIjoiTmdoYSIsImxhc3RfbmFtZSI6Ik5kemUgTWJ1aCIsImlzX3N0YWZmIjp0cnVlLCJyb2xlcyI6W119.DAxvdrAaRDv5xCZ8671lrscldPmCHEF7u_z1OPYNwyg"

HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

class WorkflowTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = HEADERS.copy()
        self.created_ids = {}
        self.errors = []

    def log(self, message: str, level: str = "INFO"):
        """Log a message"""
        prefix = {
            "INFO": "ℹ",
            "SUCCESS": "✓",
            "ERROR": "✗",
            "WARN": "⚠"
        }.get(level, "•")
        print(f"{prefix} {message}")

    def api_call(self, method: str, endpoint: str, data: Optional[Dict] = None,
                 expected_status: int = 200) -> tuple[bool, Any]:
        """Make an API call and return (success, response_data)"""
        url = f"{self.base_url}{endpoint}"

        try:
            if method == "GET":
                response = requests.get(url, headers=self.headers, timeout=10)
            elif method == "POST":
                response = requests.post(url, headers=self.headers, json=data, timeout=10)
            elif method == "PATCH":
                response = requests.patch(url, headers=self.headers, json=data, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")

            # Parse response
            try:
                response_data = response.json()
            except:
                response_data = response.text

            success = response.status_code == expected_status

            if not success:
                error_msg = f"{method} {endpoint} returned {response.status_code} (expected {expected_status})"
                if isinstance(response_data, dict):
                    error_msg += f": {json.dumps(response_data, indent=2)}"
                self.errors.append(error_msg)
                self.log(error_msg, "ERROR")

            return success, response_data

        except Exception as e:
            error_msg = f"{method} {endpoint} failed: {str(e)}"
            self.errors.append(error_msg)
            self.log(error_msg, "ERROR")
            return False, None

    def step_1_get_current_user(self):
        """Step 1: Get current user info"""
        self.log("\n=== Step 1: Get Current User ===", "INFO")
        success, data = self.api_call("GET", "/api/v1/auth/users/me/")

        if success and data:
            self.created_ids['user_id'] = data.get('id')
            self.log(f"User: {data.get('email')} (ID: {data.get('id')})", "SUCCESS")
            return True
        return False

    def step_2_create_agent(self):
        """Step 2: Create an agent"""
        self.log("\n=== Step 2: Create Agent ===", "INFO")

        # First, check what fields are required
        success, agents = self.api_call("GET", "/api/v1/agents/agents/")

        # Create agent with proper data
        user_id = self.created_ids.get('user_id')

        agent_data = {
            "user": user_id,
            "first_name": "Top",
            "last_name": "Agent",
            "email": f"agent_{int(datetime.now().timestamp())}@test.com",
            "phone": "+1234567890",
            "address": "123 Agent St",
            "city": "Agent City",
            "postal_code": "12345",
            "tier_level": 0,  # Bronze = 0
            "tax_id": "123-45-6789",
            "tax_country": "US",
            "status": "active"
        }

        success, data = self.api_call("POST", "/api/v1/agents/agents/",
                                      data=agent_data, expected_status=201)

        if success and data:
            agent_id = data.get('id')
            self.created_ids['agent_id'] = agent_id
            self.log(f"Agent created: {data.get('email')} (ID: {agent_id})", "SUCCESS")
            return True
        return False

    def step_3_create_level2_agent(self):
        """Step 3: Create a level 2 agent (referred by level 1)"""
        self.log("\n=== Step 3: Create Level 2 Agent (Downline) ===", "INFO")

        parent_agent_id = self.created_ids.get('agent_id')

        agent_data = {
            "user": self.created_ids.get('user_id'),
            "parent_agent": parent_agent_id,
            "first_name": "Level2",
            "last_name": "Agent",
            "email": f"agent_l2_{int(datetime.now().timestamp())}@test.com",
            "phone": "+1234567891",
            "address": "456 Agent Ave",
            "city": "Agent City",
            "postal_code": "12345",
            "tier_level": 0,
            "tax_id": "234-56-7890",
            "tax_country": "US",
            "status": "active"
        }

        success, data = self.api_call("POST", "/api/v1/agents/agents/",
                                      data=agent_data, expected_status=201)

        if success and data:
            agent_id = data.get('id')
            self.created_ids['agent_l2_id'] = agent_id
            self.log(f"Level 2 Agent created: {data.get('email')} (ID: {agent_id})", "SUCCESS")
            return True
        return False

    def step_4_create_customer(self):
        """Step 4: Create a customer"""
        self.log("\n=== Step 4: Create Customer ===", "INFO")

        customer_data = {
            "first_name": "Jane",
            "last_name": "Customer",
            "email": f"customer_{int(datetime.now().timestamp())}@test.com",
            "phone": "+1987654321",
            "address": "789 Customer Blvd",
            "city": "Customer City",
            "postal_code": "54321",
        }

        success, data = self.api_call("POST", "/api/v1/customers/customers/",
                                      data=customer_data, expected_status=201)

        if success and data:
            customer_id = data.get('id')
            self.created_ids['customer_id'] = customer_id
            self.log(f"Customer created: {data.get('email')} (ID: {customer_id})", "SUCCESS")
            return True
        return False

    def step_5_create_product_category(self):
        """Step 5: Create product category"""
        self.log("\n=== Step 5: Create Product Category ===", "INFO")

        category_data = {
            "name": f"Software Licenses {int(datetime.now().timestamp())}",
            "slug": f"software-licenses-{int(datetime.now().timestamp())}",
            "description": "Monthly software subscription licenses"
        }

        success, data = self.api_call("POST", "/api/v1/products/product-categories/",
                                      data=category_data, expected_status=201)

        if success and data:
            category_id = data.get('id')
            self.created_ids['category_id'] = category_id
            self.log(f"Category created: {data.get('name')} (ID: {category_id})", "SUCCESS")
            return True
        return False

    def step_6_create_product(self):
        """Step 6: Create a product"""
        self.log("\n=== Step 6: Create Product ===", "INFO")

        category_id = self.created_ids.get('category_id')

        product_data = {
            "name": f"Premium Software License {int(datetime.now().timestamp())}",
            "slug": f"premium-license-{int(datetime.now().timestamp())}",
            "description": "Premium tier software license with all features",
            "category": category_id,
            "is_active": True,
            "is_subscription": True,
            "base_price": "99.99"
        }

        success, data = self.api_call("POST", "/api/v1/products/products/",
                                      data=product_data, expected_status=201)

        if success and data:
            product_id = data.get('id')
            self.created_ids['product_id'] = product_id
            self.log(f"Product created: {data.get('name')} (ID: {product_id})", "SUCCESS")
            return True
        return False

    def step_7_create_transaction(self):
        """Step 7: Create a transaction"""
        self.log("\n=== Step 7: Create Transaction ===", "INFO")

        transaction_data = {
            "customer": self.created_ids.get('customer_id'),
            "product": self.created_ids.get('product_id'),
            "agent": self.created_ids.get('agent_l2_id'),  # Use level 2 agent for multi-level commissions
            "amount": "99.99",
            "transaction_type": "sale",
            "status": "completed",
            "description": "Monthly subscription payment"
        }

        success, data = self.api_call("POST", "/api/v1/transactions/transactions/",
                                      data=transaction_data, expected_status=201)

        if success and data:
            transaction_id = data.get('id')
            self.created_ids['transaction_id'] = transaction_id
            self.log(f"Transaction created: ${data.get('amount')} (ID: {transaction_id})", "SUCCESS")
            return True
        return False

    def step_8_calculate_commissions(self):
        """Step 8: Calculate commissions for the transaction"""
        self.log("\n=== Step 8: Calculate Commissions ===", "INFO")

        transaction_id = self.created_ids.get('transaction_id')
        endpoint = f"/api/v1/transactions/transactions/{transaction_id}/calculate_commissions/"

        success, data = self.api_call("POST", endpoint, data={})

        if success and data:
            self.log(f"Commissions calculated!", "SUCCESS")
            if isinstance(data, dict):
                self.log(f"Commission data: {json.dumps(data, indent=2)}", "INFO")
            return True
        return False

    def step_9_view_commissions(self):
        """Step 9: View generated commissions"""
        self.log("\n=== Step 9: View Generated Commissions ===", "INFO")

        success, data = self.api_call("GET", "/api/v1/commissions/commissions/")

        if success and data:
            count = data.get('count', 0)
            self.log(f"Total commissions: {count}", "SUCCESS")

            if count > 0:
                results = data.get('results', [])
                for commission in results:
                    self.log(f"  - Level {commission.get('level')}: ${commission.get('amount')} "
                           f"({commission.get('rate')}%) - Status: {commission.get('status')}", "INFO")
            return True
        return False

    def step_10_debug_subscriptions(self):
        """Step 10: Debug subscription endpoints"""
        self.log("\n=== Step 10: Debug Subscription Endpoints ===", "INFO")

        # Try to get the error details
        import requests
        url = f"{self.base_url}/api/v1/subscriptions/"
        response = requests.get(url, headers=self.headers, timeout=10)

        self.log(f"Subscription endpoint status: {response.status_code}", "INFO")

        if response.status_code == 500:
            # Try to extract error from HTML
            text = response.text
            if "AttributeError" in text:
                self.log("Found AttributeError in subscriptions endpoint", "ERROR")
                # Extract the error message
                import re
                error_match = re.search(r'<pre class="exception_value">(.*?)</pre>', text, re.DOTALL)
                if error_match:
                    error_msg = error_match.group(1).strip()
                    self.log(f"Error: {error_msg}", "ERROR")

        return response.status_code == 200

    def step_11_debug_audit_logs(self):
        """Step 11: Debug audit log endpoints"""
        self.log("\n=== Step 11: Debug Audit Log Endpoints ===", "INFO")

        # Try to get the error details
        import requests
        url = f"{self.base_url}/api/v1/audit/logs/"
        response = requests.get(url, headers=self.headers, timeout=10)

        self.log(f"Audit logs endpoint status: {response.status_code}", "INFO")

        if response.status_code == 500:
            text = response.text
            if "ProgrammingError" in text:
                self.log("Found ProgrammingError in audit logs endpoint", "ERROR")
                import re
                error_match = re.search(r'<pre class="exception_value">(.*?)</pre>', text, re.DOTALL)
                if error_match:
                    error_msg = error_match.group(1).strip()
                    self.log(f"Error: {error_msg}", "ERROR")

        return response.status_code == 200

    def run_workflow(self):
        """Run the complete workflow"""
        self.log("="*80, "INFO")
        self.log("REANALYTICS API - COMPLETE BUSINESS LOGIC WORKFLOW TEST", "INFO")
        self.log("="*80, "INFO")

        steps = [
            self.step_1_get_current_user,
            self.step_2_create_agent,
            self.step_3_create_level2_agent,
            self.step_4_create_customer,
            self.step_5_create_product_category,
            self.step_6_create_product,
            self.step_7_create_transaction,
            self.step_8_calculate_commissions,
            self.step_9_view_commissions,
            self.step_10_debug_subscriptions,
            self.step_11_debug_audit_logs,
        ]

        for i, step in enumerate(steps, 1):
            try:
                success = step()
                if not success and i < 9:  # Don't fail on debug steps
                    self.log(f"Step {i} failed, stopping workflow", "ERROR")
                    break
            except Exception as e:
                self.log(f"Step {i} raised exception: {str(e)}", "ERROR")
                break

        # Print summary
        self.print_summary()

    def print_summary(self):
        """Print workflow summary"""
        self.log("\n" + "="*80, "INFO")
        self.log("WORKFLOW SUMMARY", "INFO")
        self.log("="*80, "INFO")

        self.log(f"Total errors: {len(self.errors)}", "INFO")

        if self.errors:
            self.log("\nErrors encountered:", "ERROR")
            for error in self.errors:
                self.log(f"  - {error}", "ERROR")

        self.log("\nCreated Resources:", "INFO")
        for resource_type, resource_id in self.created_ids.items():
            self.log(f"  {resource_type}: {resource_id}", "SUCCESS")

        self.log("="*80, "INFO")

def main():
    tester = WorkflowTester()
    tester.run_workflow()
    return 0 if len(tester.errors) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
