#!/bin/bash

# ReAnalytics Backend Test Runner Script
# Quick commands for running tests

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}ReAnalytics Backend Test Runner${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Activate virtual environment if not already activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${YELLOW}Activating virtual environment...${NC}"
    source .venv/bin/activate
fi

# Parse command line arguments
COMMAND=${1:-all}

case $COMMAND in
    all)
        echo -e "${GREEN}Running all tests...${NC}"
        pytest -v
        ;;

    coverage)
        echo -e "${GREEN}Running tests with coverage report...${NC}"
        pytest --cov=apps --cov-report=html --cov-report=term-missing
        echo ""
        echo -e "${BLUE}Coverage report generated in htmlcov/index.html${NC}"
        ;;

    fast)
        echo -e "${GREEN}Running tests in fast mode (no coverage)...${NC}"
        pytest -x --no-cov
        ;;

    parallel)
        echo -e "${GREEN}Running tests in parallel...${NC}"
        pytest -n auto --no-cov
        ;;

    models)
        echo -e "${GREEN}Running model tests only...${NC}"
        pytest -m models -v
        ;;

    integration)
        echo -e "${GREEN}Running integration tests only...${NC}"
        pytest -m integration -v
        ;;

    tasks)
        echo -e "${GREEN}Running Celery task tests only...${NC}"
        pytest -m tasks -v
        ;;

    security)
        echo -e "${GREEN}Running security-critical tests only...${NC}"
        pytest -m security -v
        ;;

    commissions)
        echo -e "${GREEN}Running commission tests...${NC}"
        pytest apps/commissions/tests/ -v
        ;;

    agents)
        echo -e "${GREEN}Running agent tests...${NC}"
        pytest apps/agents/tests/ -v
        ;;

    integration-full)
        echo -e "${GREEN}Running all integration tests...${NC}"
        pytest tests/integration/ -v
        ;;

    failed)
        echo -e "${GREEN}Re-running last failed tests...${NC}"
        pytest --lf -v
        ;;

    slow)
        echo -e "${GREEN}Running slow tests only...${NC}"
        pytest -m slow -v
        ;;

    no-slow)
        echo -e "${GREEN}Running tests excluding slow tests...${NC}"
        pytest -m "not slow" -v
        ;;

    install)
        echo -e "${GREEN}Installing test dependencies...${NC}"
        pip install pytest pytest-django pytest-cov factory-boy faker freezegun pytest-mock pytest-xdist
        echo -e "${BLUE}Test dependencies installed!${NC}"
        ;;

    help)
        echo -e "${BLUE}Usage: ./RUN_TESTS.sh [command]${NC}"
        echo ""
        echo "Commands:"
        echo "  all              Run all tests (default)"
        echo "  coverage         Run tests with coverage report"
        echo "  fast             Run tests quickly without coverage"
        echo "  parallel         Run tests in parallel (faster)"
        echo "  models           Run model tests only"
        echo "  integration      Run integration tests only"
        echo "  tasks            Run Celery task tests only"
        echo "  security         Run security-critical tests only"
        echo "  commissions      Run commission app tests"
        echo "  agents           Run agent app tests"
        echo "  integration-full Run all integration tests"
        echo "  failed           Re-run last failed tests"
        echo "  slow             Run slow tests only"
        echo "  no-slow          Skip slow tests"
        echo "  install          Install test dependencies"
        echo "  help             Show this help message"
        echo ""
        echo "Examples:"
        echo "  ./RUN_TESTS.sh coverage"
        echo "  ./RUN_TESTS.sh fast"
        echo "  ./RUN_TESTS.sh commissions"
        ;;

    *)
        echo -e "${YELLOW}Unknown command: $COMMAND${NC}"
        echo "Run './RUN_TESTS.sh help' for usage"
        exit 1
        ;;
esac

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}Test execution complete!${NC}"
echo -e "${BLUE}========================================${NC}"
