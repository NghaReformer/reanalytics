#!/bin/bash
# Quick API test script for ReAnalytics backend

# Auto-detect port or use argument
if [ -z "$1" ]; then
    # Check if port 8001 has the ReAnalytics backend
    if curl -s http://localhost:8001/api/v1/core/live/ > /dev/null 2>&1; then
        BASE_URL="http://localhost:8001"
    else
        BASE_URL="http://localhost:8000"
    fi
else
    BASE_URL="$1"
fi

echo "=========================================="
echo "  Testing ReAnalytics Backend API"
echo "  Base URL: $BASE_URL"
echo "=========================================="
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test function
test_endpoint() {
    local name="$1"
    local endpoint="$2"
    local expected_status="${3:-200}"

    echo -n "Testing $name... "

    response=$(curl -s -w "\n%{http_code}" "$BASE_URL$endpoint")
    status_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | head -n-1)

    if [ "$status_code" -eq "$expected_status" ]; then
        echo -e "${GREEN}✓ PASS${NC} (HTTP $status_code)"
        if [ -n "$body" ]; then
            echo "$body" | python3 -m json.tool 2>/dev/null | head -20
        fi
    else
        echo -e "${RED}✗ FAIL${NC} (Expected $expected_status, got $status_code)"
        echo "$body"
    fi
    echo ""
}

# Run tests
echo "1. Health Check Endpoints"
echo "─────────────────────────────────────────"
test_endpoint "Liveness Check" "/api/v1/core/live/"
test_endpoint "Readiness Check" "/api/v1/core/ready/"
test_endpoint "Health Check" "/api/v1/core/health/"

echo ""
echo "2. Public Configuration Endpoints"
echo "─────────────────────────────────────────"
test_endpoint "Public Branding" "/api/v1/core/branding/public/"
test_endpoint "Commission Rates" "/api/v1/core/config/commission-rates/"

echo ""
echo "3. API Documentation"
echo "─────────────────────────────────────────"
test_endpoint "Swagger Schema" "/api/schema/"
echo "Interactive docs available at:"
echo "  - Swagger UI: $BASE_URL/api/docs/"
echo "  - ReDoc: $BASE_URL/api/redoc/"
echo "  - Admin: $BASE_URL/admin/"

echo ""
echo "=========================================="
echo "  Test Summary"
echo "=========================================="
echo "If all tests passed, your backend is working correctly!"
echo ""
echo "Next steps:"
echo "  1. Create a superuser: python manage.py createsuperuser"
echo "  2. Access admin panel: $BASE_URL/admin/"
echo "  3. Test authenticated endpoints with a valid JWT token"
echo ""
