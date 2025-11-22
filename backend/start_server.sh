#!/bin/bash
# Start the ReAnalytics Django development server
# Usage: ./start_server.sh [port]
# Default port: 7000

PORT=${1:-7000}

# Navigate to backend directory
cd "$(dirname "$0")"

# Activate virtual environment
source .venv/bin/activate

# Start server with --noreload flag (fixes WSL autoreload issues)
echo "Starting Django server on port $PORT..."
echo "Access Swagger UI at: http://localhost:$PORT/api/docs/"
echo "Press Ctrl+C to stop"
echo ""

python manage.py runserver "$PORT" --noreload
