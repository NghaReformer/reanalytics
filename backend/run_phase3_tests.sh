#!/bin/bash

# Phase 3 Test Execution Script
# Runs comprehensive tests for commission calculations, webhooks, hierarchies, and billing

set -e  # Exit on error

echo "========================================"
echo "ReAnalytics Phase 3: Critical Tests"
echo "========================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Activate virtual environment if not already active
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${YELLOW}Activating virtual environment...${NC}"
    source .venv/bin/activate || source venv/bin/activate || echo "No venv found, continuing..."
fi

echo -e "${BLUE}Installing/updating test dependencies...${NC}"
pip install -q pytest pytest-django pytest-cov factory-boy faker

echo ""
echo "========================================"
echo "Running Test Suites"
echo "========================================"
echo ""

# Task 3.1: Commission Calculation Tests
echo -e "${BLUE}[Task 3.1] Running Commission Calculation Tests...${NC}"
pytest apps/commissions/tests/test_commission_calculations.py -v --tb=short || true

echo ""

# Task 3.2: Payment Webhook Tests
echo -e "${BLUE}[Task 3.2] Running Payment Webhook Tests...${NC}"
pytest apps/payments/tests/test_webhooks.py -v --tb=short || true

echo ""

# Task 3.3: Agent Hierarchy Tests
echo -e "${BLUE}[Task 3.3] Running Agent Hierarchy Tests...${NC}"
pytest apps/agents/tests/test_agent_hierarchy.py -v --tb=short || true

echo ""

# Task 3.4: Subscription Billing Tests
echo -e "${BLUE}[Task 3.4] Running Subscription Billing Tests...${NC}"
pytest apps/subscriptions/tests/test_billing.py -v --tb=short || true

echo ""
echo "========================================"
echo "Running Full Test Suite with Coverage"
echo "========================================"
echo ""

# Run all Phase 3 tests with coverage
pytest \
    apps/commissions/tests/test_commission_calculations.py \
    apps/payments/tests/test_webhooks.py \
    apps/agents/tests/test_agent_hierarchy.py \
    apps/subscriptions/tests/test_billing.py \
    -v \
    --cov=apps/commissions \
    --cov=apps/payments \
    --cov=apps/agents \
    --cov=apps/subscriptions \
    --cov=apps/transactions \
    --cov-report=term-missing \
    --cov-report=html:htmlcov_phase3 \
    --cov-report=json:coverage_phase3.json \
    --junit-xml=test_results_phase3.xml \
    || true

echo ""
echo "========================================"
echo "Test Execution Complete"
echo "========================================"
echo ""
echo -e "${GREEN}Coverage report generated:${NC}"
echo "  - HTML: htmlcov_phase3/index.html"
echo "  - JSON: coverage_phase3.json"
echo "  - JUnit XML: test_results_phase3.xml"
echo ""
echo -e "${GREEN}To view HTML coverage report:${NC}"
echo "  python -m http.server 8000 --directory htmlcov_phase3"
echo "  Then open: http://localhost:8000"
echo ""

# Generate summary statistics
echo "========================================"
echo "Test Statistics Summary"
echo "========================================"

echo ""
echo "Counting test cases..."
echo ""

echo -e "${BLUE}Task 3.1 - Commission Calculation Tests:${NC}"
grep -c "def test_" apps/commissions/tests/test_commission_calculations.py || echo "0"

echo -e "${BLUE}Task 3.2 - Payment Webhook Tests:${NC}"
grep -c "def test_" apps/payments/tests/test_webhooks.py || echo "0"

echo -e "${BLUE}Task 3.3 - Agent Hierarchy Tests:${NC}"
grep -c "def test_" apps/agents/tests/test_agent_hierarchy.py || echo "0"

echo -e "${BLUE}Task 3.4 - Subscription Billing Tests:${NC}"
grep -c "def test_" apps/subscriptions/tests/test_billing.py || echo "0"

echo ""
echo -e "${GREEN}Phase 3 Testing Complete!${NC}"
