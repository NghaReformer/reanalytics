#!/bin/bash
# Comprehensive API Testing Script for ReAnalytics Backend
# Usage: ./test_api_comprehensive.sh <access_token>

TOKEN="${1}"

if [ -z "$TOKEN" ]; then
    echo "Error: Access token required"
    echo "Usage: ./test_api_comprehensive.sh <access_token>"
    exit 1
fi

BASE_URL="http://localhost:7000"
RESULTS_FILE="test_results.txt"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to test endpoint
test_endpoint() {
    local method=$1
    local endpoint=$2
    local description=$3
    local data=$4

    echo "-----------------------------------"
    echo "TEST: $description"
    echo "Endpoint: $method $endpoint"

    if [ -z "$data" ]; then
        response=$(curl -s -w "\n%{http_code}" -X $method "${BASE_URL}${endpoint}" \
            -H "Authorization: Bearer $TOKEN" \
            -H "Content-Type: application/json")
    else
        response=$(curl -s -w "\n%{http_code}" -X $method "${BASE_URL}${endpoint}" \
            -H "Authorization: Bearer $TOKEN" \
            -H "Content-Type: application/json" \
            -d "$data")
    fi

    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')

    if [ "$http_code" -ge 200 ] && [ "$http_code" -lt 300 ]; then
        echo -e "${GREEN}✓ SUCCESS${NC} - HTTP $http_code"
        echo "Response: $(echo $body | head -c 200)..."
    elif [ "$http_code" -ge 400 ] && [ "$http_code" -lt 500 ]; then
        echo -e "${YELLOW}⚠ CLIENT ERROR${NC} - HTTP $http_code"
        echo "Response: $(echo $body | head -c 200)..."
    else
        echo -e "${RED}✗ ERROR${NC} - HTTP $http_code"
        echo "Response: $(echo $body | head -c 200)..."
    fi

    echo ""

    # Log to file
    echo "[$method] $endpoint - HTTP $http_code" >> "$RESULTS_FILE"
}

# Clear previous results
> "$RESULTS_FILE"

echo "========================================"
echo "  ReAnalytics API Comprehensive Testing"
echo "========================================"
echo ""
echo "Test Results will be saved to: $RESULTS_FILE"
echo ""

# ===========================
# 1. AUTHENTICATION & USERS
# ===========================
echo "=== 1. AUTHENTICATION & USERS ==="
test_endpoint "GET" "/api/v1/auth/users/me/" "Get Current User"
test_endpoint "GET" "/api/v1/auth/users/" "List All Users"

# ===========================
# 2. GEOGRAPHY
# ===========================
echo "=== 2. GEOGRAPHY ==="
test_endpoint "GET" "/api/v1/geography/countries/" "List Countries"
test_endpoint "GET" "/api/v1/geography/regions/" "List Regions"
test_endpoint "GET" "/api/v1/geography/cities/" "List Cities"

# ===========================
# 3. SCHOOLS
# ===========================
echo "=== 3. SCHOOLS ==="
test_endpoint "GET" "/api/v1/schools/" "List Schools"
test_endpoint "GET" "/api/v1/schools/faculties/" "List Faculties"
test_endpoint "GET" "/api/v1/schools/specializations/" "List Specializations"

# ===========================
# 4. PRODUCTS
# ===========================
echo "=== 4. PRODUCTS ==="
test_endpoint "GET" "/api/v1/products/" "List Products"
test_endpoint "GET" "/api/v1/products/categories/" "List Product Categories"

# ===========================
# 5. AGENTS
# ===========================
echo "=== 5. AGENTS ==="
test_endpoint "GET" "/api/v1/agents/" "List Agents"
test_endpoint "GET" "/api/v1/agents/tiers/" "List Agent Tiers"
test_endpoint "GET" "/api/v1/agents/agent-relationships/" "List Agent Relationships"

# ===========================
# 6. CUSTOMERS
# ===========================
echo "=== 6. CUSTOMERS ==="
test_endpoint "GET" "/api/v1/customers/" "List Customers"
test_endpoint "GET" "/api/v1/customers/segments/" "List Customer Segments"

# ===========================
# 7. SUBSCRIPTIONS
# ===========================
echo "=== 7. SUBSCRIPTIONS ==="
test_endpoint "GET" "/api/v1/subscriptions/" "List Subscriptions"
test_endpoint "GET" "/api/v1/subscriptions/events/" "List Subscription Events"

# ===========================
# 8. TRANSACTIONS
# ===========================
echo "=== 8. TRANSACTIONS ==="
test_endpoint "GET" "/api/v1/transactions/" "List Transactions"

# ===========================
# 9. COMMISSIONS
# ===========================
echo "=== 9. COMMISSIONS ==="
test_endpoint "GET" "/api/v1/commissions/" "List Commissions"
test_endpoint "GET" "/api/v1/commissions/commission-payments/" "List Commission Payments"

# ===========================
# 10. PAYMENTS
# ===========================
echo "=== 10. PAYMENTS ==="
test_endpoint "GET" "/api/v1/payments/stripe/customers/" "List Stripe Customers"
test_endpoint "GET" "/api/v1/payments/stripe/payments/" "List Stripe Payments"
test_endpoint "GET" "/api/v1/payments/stripe/subscriptions/" "List Stripe Subscriptions"
test_endpoint "GET" "/api/v1/payments/paypal/accounts/" "List PayPal Accounts"
test_endpoint "GET" "/api/v1/payments/paypal/payments/" "List PayPal Payments"

# ===========================
# 11. REPORTS
# ===========================
echo "=== 11. REPORTS ==="
test_endpoint "GET" "/api/v1/reports/sales-summary/" "Sales Summary Report"
test_endpoint "GET" "/api/v1/reports/commission-summary/" "Commission Summary Report"
test_endpoint "GET" "/api/v1/reports/agent-performance/" "Agent Performance Report"

# ===========================
# 12. QUICKBOOKS
# ===========================
echo "=== 12. QUICKBOOKS ==="
test_endpoint "GET" "/api/v1/quickbooks/connection-status/" "QuickBooks Connection Status"

# ===========================
# 13. AUDIT
# ===========================
echo "=== 13. AUDIT ==="
test_endpoint "GET" "/api/v1/audit/audit-logs/" "List Audit Logs"
test_endpoint "GET" "/api/v1/audit/data-access-logs/" "List Data Access Logs"

# ===========================
# 14. CORE / HEALTH
# ===========================
echo "=== 14. CORE / HEALTH ==="
test_endpoint "GET" "/api/v1/core/health/" "Health Check"
test_endpoint "GET" "/api/v1/core/live/" "Liveness Check"
test_endpoint "GET" "/api/v1/core/ready/" "Readiness Check"

# ===========================
# 15. REFERRALS
# ===========================
echo "=== 15. REFERRALS ==="
test_endpoint "GET" "/api/v1/referrals/" "List Referrals"

# ===========================
# 16. TESTIMONIALS
# ===========================
echo "=== 16. TESTIMONIALS ==="
test_endpoint "GET" "/api/v1/testimonials/" "List Testimonials"

echo "========================================"
echo "  Testing Complete!"
echo "========================================"
echo ""
echo "Results summary in: $RESULTS_FILE"
echo ""

# Generate summary
echo "=== SUMMARY ===" | tee -a "$RESULTS_FILE"
total=$(grep -c "HTTP" "$RESULTS_FILE")
success=$(grep -c "HTTP 200" "$RESULTS_FILE")
not_found=$(grep -c "HTTP 404" "$RESULTS_FILE")
unauthorized=$(grep -c "HTTP 401\|HTTP 403" "$RESULTS_FILE")
errors=$(grep -c "HTTP 500" "$RESULTS_FILE")

echo "Total tests: $total" | tee -a "$RESULTS_FILE"
echo "Successful (200): $success" | tee -a "$RESULTS_FILE"
echo "Not Found (404): $not_found" | tee -a "$RESULTS_FILE"
echo "Unauthorized (401/403): $unauthorized" | tee -a "$RESULTS_FILE"
echo "Server Errors (500): $errors" | tee -a "$RESULTS_FILE"
