# ReAnalytics Backend - Quick Start

## Current Situation
Port 8000 is being used by LOCAL_BANK API, so the ReAnalytics backend will run on **port 8001**.

---

## Start the Backend (3 Simple Steps)

### Step 1: Install Redis (if not already installed)
```bash
sudo apt update
sudo apt install redis-server -y
sudo service redis-server start
```

### Step 2: Configure Database
```bash
cd /mnt/d/scripts_path/reanalytics/backend

# Copy environment template
cp .env.example .env

# Edit with your database credentials
nano .env
```

**Required changes in .env:**
```bash
DEBUG=True
SECRET_KEY=your-long-secret-key-here-at-least-50-characters
DB_NAME=reanalytics
DB_USER=postgres
DB_PASSWORD=your_postgres_password
```

### Step 3: Create Database (if it doesn't exist)
```bash
# Create the database
sudo -u postgres psql -c "CREATE DATABASE reanalytics;"
```

### Step 4: Start the Server
```bash
cd /mnt/d/scripts_path/reanalytics/backend
./start.sh
```

The script will automatically:
- ✓ Activate virtual environment
- ✓ Install dependencies
- ✓ Run migrations
- ✓ Detect port 8000 is in use
- ✓ Start server on port 8001

---

## Access Your Backend

Once running, access at:

### API Endpoints:
- **API Docs**: http://localhost:8001/api/docs/
- **Admin Panel**: http://localhost:8001/admin/
- **Health Check**: http://localhost:8001/api/v1/core/health/

### Test the Backend:
```bash
# In a new terminal
cd /mnt/d/scripts_path/reanalytics/backend
./test_api.sh
```

Or manually:
```bash
curl http://localhost:8001/api/v1/core/health/
```

---

## Manual Start (if you prefer)

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
python manage.py migrate
python manage.py runserver 8001
```

---

## Create Admin User

After the server is running, open a new terminal:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
python manage.py createsuperuser
```

Then login at: http://localhost:8001/admin/

---

## Troubleshooting

### Redis not installed?
```bash
sudo apt install redis-server
sudo service redis-server start
redis-cli ping  # Should return "PONG"
```

### Database doesn't exist?
```bash
sudo -u postgres psql
CREATE DATABASE reanalytics;
\q
```

### Port 8001 also in use?
```bash
python manage.py runserver 8002  # Try port 8002
```

### See what's running on ports
```bash
netstat -tuln | grep LISTEN
```

---

## Stop the Server

Press `Ctrl+C` in the terminal where the server is running.

---

## Production Deployment

For production deployment, see:
- **DEPLOYMENT_RUNBOOK.md** - Full deployment guide
- **MONITORING_GUIDE.md** - Monitoring and observability
- **.env.example** - All available configuration options
