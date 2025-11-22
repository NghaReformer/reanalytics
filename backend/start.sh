#!/bin/bash
# Quick start script for ReAnalytics backend

set -e  # Exit on error

echo "=========================================="
echo "  ReAnalytics Backend Startup"
echo "=========================================="
echo ""

# Check if we're in the right directory
if [ ! -f "manage.py" ]; then
    echo "Error: manage.py not found. Please run this script from the backend directory."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Error: Virtual environment not found at .venv"
    echo "Creating virtual environment..."
    python3 -m venv .venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo "1. Activating virtual environment..."
source .venv/bin/activate
echo "✓ Virtual environment activated"

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo ""
    echo "Warning: .env file not found!"
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "IMPORTANT: Please edit .env file with your database credentials before continuing."
    echo "Run: nano .env"
    echo ""
    read -p "Press Enter after editing .env, or Ctrl+C to exit..."
fi

# Check if PostgreSQL is running
echo ""
echo "2. Checking PostgreSQL..."
if pg_isready -q; then
    echo "✓ PostgreSQL is running"
else
    echo "✗ PostgreSQL is not running"
    echo "Starting PostgreSQL..."
    sudo service postgresql start || echo "Warning: Could not start PostgreSQL automatically"
fi

# Check if Redis is running
echo ""
echo "3. Checking Redis..."
if redis-cli ping > /dev/null 2>&1; then
    echo "✓ Redis is running"
else
    echo "✗ Redis is not running"
    echo "Starting Redis..."
    sudo service redis-server start || echo "Warning: Could not start Redis automatically"
fi

# Install/update dependencies
echo ""
echo "4. Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Run migrations
echo ""
echo "5. Running database migrations..."
python manage.py migrate --noinput
echo "✓ Migrations complete"

# Collect static files (if needed)
echo ""
echo "6. Collecting static files..."
python manage.py collectstatic --noinput --clear > /dev/null 2>&1 || echo "Skipped (not critical for development)"

# Run system check
echo ""
echo "7. Running system checks..."
python manage.py check --deploy > /dev/null 2>&1 && echo "✓ System check passed" || echo "⚠ Some warnings found (check with: python manage.py check --deploy)"

echo ""
echo "=========================================="
echo "  Backend Ready!"
echo "=========================================="
echo ""

# Check if port 8000 is in use
if netstat -tuln 2>/dev/null | grep -q ":8000 "; then
    PORT=8001
    echo "⚠ Port 8000 is in use, using port 8001 instead"
else
    PORT=8000
fi

echo "Starting development server on http://localhost:$PORT"
echo ""
echo "Health check endpoints:"
echo "  - http://localhost:$PORT/api/v1/core/live/"
echo "  - http://localhost:$PORT/api/v1/core/ready/"
echo "  - http://localhost:$PORT/api/v1/core/health/"
echo ""
echo "API Documentation:"
echo "  - http://localhost:$PORT/api/docs/"
echo "  - http://localhost:$PORT/admin/"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=========================================="
echo ""

# Start the development server
python manage.py runserver $PORT
