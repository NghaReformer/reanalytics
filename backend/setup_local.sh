#!/bin/bash
# Local development setup script for ReAnalytics backend

set -e

echo "=========================================="
echo "  ReAnalytics Backend - Local Setup"
echo "=========================================="
echo ""

# Step 1: Fix Redis permissions
echo "Step 1: Fixing Redis permissions..."
sudo chmod 644 /etc/redis/redis.conf
sudo chown redis:redis /etc/redis/redis.conf
sudo systemctl restart redis-server
echo "✓ Redis configured"
echo ""

# Step 2: Check if PostgreSQL database exists
echo "Step 2: Setting up PostgreSQL database..."
if sudo -u postgres psql -lqt | cut -d \| -f 1 | grep -qw reanalytics; then
    echo "✓ Database 'reanalytics' already exists"
else
    echo "Creating database 'reanalytics'..."
    sudo -u postgres psql -c "CREATE DATABASE reanalytics;"
    echo "✓ Database created"
fi
echo ""

# Step 3: Update .env if needed
echo "Step 3: Checking .env configuration..."
if grep -q "^DATABASE_URL=" .env; then
    echo "✓ DATABASE_URL already configured"
else
    echo "Adding DATABASE_URL to .env..."
    echo "" >> .env
    echo "# Database Connection (Local Development)" >> .env
    echo "DATABASE_URL=postgresql://postgres:postgres@localhost:5432/reanalytics" >> .env
    echo "✓ DATABASE_URL added"
fi
echo ""

# Step 4: Run migrations
echo "Step 4: Running database migrations..."
.venv/bin/python manage.py migrate
echo "✓ Migrations complete"
echo ""

# Step 5: Verify Redis
echo "Step 5: Verifying Redis..."
if redis-cli ping > /dev/null 2>&1; then
    echo "✓ Redis is running"
else
    echo "⚠ Redis not responding, but continuing..."
fi
echo ""

echo "=========================================="
echo "  Setup Complete!"
echo "=========================================="
echo ""
echo "To start the server:"
echo "  .venv/bin/python manage.py runserver 8001"
echo ""
echo "Optional: Create admin user"
echo "  .venv/bin/python manage.py createsuperuser"
echo ""
