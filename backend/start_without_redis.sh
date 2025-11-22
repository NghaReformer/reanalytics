#!/bin/bash
# Start backend without Redis (for development when Redis isn't working)

set -e

echo "=========================================="
echo "  Starting ReAnalytics Backend"
echo "  (Without Redis)"
echo "=========================================="
echo ""

# Check if database exists
echo "Checking PostgreSQL database..."
if sudo -u postgres psql -lqt | cut -d \| -f 1 | grep -qw reanalytics; then
    echo "✓ Database exists"
else
    echo "Creating database..."
    sudo -u postgres psql -c "CREATE DATABASE reanalytics;"
    echo "✓ Database created"
fi
echo ""

# Run migrations
echo "Running migrations..."
.venv/bin/python manage.py migrate --noinput
echo "✓ Migrations complete"
echo ""

echo "=========================================="
echo "  Starting server on port 8001"
echo "  (Redis features will be disabled)"
echo "=========================================="
echo ""
echo "API Documentation: http://localhost:8001/api/docs/"
echo "Admin Panel: http://localhost:8001/admin/"
echo "Health Check: http://localhost:8001/api/v1/core/health/"
echo ""
echo "Note: Celery tasks and caching disabled (Redis not available)"
echo "Press Ctrl+C to stop"
echo ""

# Start server
.venv/bin/python manage.py runserver 8001
