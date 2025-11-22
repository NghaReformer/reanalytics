# Swagger UI Server Configuration - FIXED

## Issue Resolved
The Swagger UI "Servers" dropdown was showing only `http://localhost:8000` and `https://api.reanalytics.com`, but the development server runs on port **7000**.

## What Was Fixed

### 1. Updated `config/settings.py`
Added correct server URLs to SPECTACULAR_SETTINGS:
```python
'SERVERS': [
    {'url': 'http://localhost:7000', 'description': 'Local development server (port 7000)'},
    {'url': 'http://localhost:8000', 'description': 'Alternative development server (port 8000)'},
    {'url': 'https://api.reanalytics.com', 'description': 'Production server'},
],
```

The duplicate `SERVERS` configuration at the end of SPECTACULAR_SETTINGS has been removed.

### 2. Created `start_server.sh` Script
A reliable startup script that uses `--noreload` flag to avoid WSL autoreload issues.

## How to Start the Server

### Option 1: Using the Start Script (Recommended)
```bash
cd /mnt/d/scripts_path/reanalytics/backend
./start_server.sh

# Or specify a custom port:
./start_server.sh 8000
```

### Option 2: Manual Start
```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
python manage.py runserver 7000 --noreload
```

## Testing the API with Swagger UI

1. Start the server using one of the methods above

2. Open your browser and navigate to: **http://localhost:7000/api/docs/**

3. In the Swagger UI:
   - Click the **"Servers"** dropdown at the top
   - You should now see three options:
     - `http://localhost:7000 - Local development server (port 7000)` ← **SELECT THIS**
     - `http://localhost:8000 - Alternative development server (port 8000)`
     - `https://api.reanalytics.com - Production server`

4. Select `http://localhost:7000`

### Authenticating to Test Endpoints

1. Find the **POST /api/v1/auth/login/** endpoint
2. Click "Try it out"
3. Enter your credentials:
   ```json
   {
     "email": "ngha@reanalytics.com",
     "password": "94259603"
   }
   ```
4. Click "Execute"
5. Copy the `access` token from the response
6. Click the **"Authorize"** button at the top of the page
7. Enter: `Bearer <your-access-token>`
   - Example: `Bearer eyJ0eXAiOiJKV1QiLCJhbGc...`
8. Click "Authorize"
9. Click "Close"

Now you can test all authenticated endpoints!

## Quick Access URLs

- **Swagger UI**: http://localhost:7000/api/docs/
- **ReDoc**: http://localhost:7000/api/redoc/
- **OpenAPI Schema**: http://localhost:7000/api/schema/
- **Admin Panel**: http://localhost:7000/admin/

## Superuser Credentials

- **Email**: ngha@reanalytics.com
- **Password**: 94259603

## Notes

- The `--noreload` flag is necessary in WSL because Django's autoreloader has issues in this environment
- The server runs on port 7000 by default to avoid conflicts with other services
- All CSP restrictions have been relaxed for `/api/docs/` to allow Swagger UI resources to load
- Static files have been collected for drf-spectacular-sidecar package
