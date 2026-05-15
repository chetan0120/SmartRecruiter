# Quick Start Guide

Get SmartRecruit up and running in 5 minutes!

## Prerequisites

- Docker and Docker Compose installed
- Python 3.11+ (optional, for local development)

## Option 1: Docker (Recommended)

### Step 1: Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd smart-recruitment-platform

# Run setup script (creates .env, starts services, seeds DB)
bash setup.sh
```

Or manually:

```bash
# Start services
docker-compose up -d

# Seed MongoDB (optional)
python3 seed_mongodb.py
```

### Step 2: Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/swagger/

### Step 3: Test the Application

1. **Sign up as Candidate**:
   - Go to http://localhost:3000/signup.html
   - Fill form, submit
   - Check console/email for OTP
   - Verify OTP

2. **Upload Resume**:
   - Login to candidate dashboard
   - Upload a PDF/DOCX resume
   - See parsed skills, experience, education

3. **Create JD (Recruiter)**:
   - Sign up as recruiter
   - Create a job description
   - View matched candidates

## Option 2: Local Development

### Backend

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export SECRET_KEY="your-secret-key"
export MONGODB_HOST="localhost"
export MONGODB_PORT=27017
export MONGODB_DB="smartrecruit"

# Run server
python manage.py runserver
```

### Frontend

```bash
cd frontend

# Serve with Python
python -m http.server 3000

# Or use any static file server
# npx serve .
```

### MongoDB

```bash
# Using Docker
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# Or install MongoDB locally
```

## Testing

```bash
# Run all tests
bash run_tests.sh

# Or manually
cd backend
python manage.py test api.tests
```

## Troubleshooting

### MongoDB Connection Error

```bash
# Check if MongoDB is running
docker ps | grep mongodb

# Check logs
docker-compose logs mongodb
```

### Backend Not Starting

```bash
# Check logs
docker-compose logs backend

# Rebuild
docker-compose up -d --build backend
```

### Frontend Not Loading

```bash
# Check if nginx is running
docker ps | grep frontend

# Check API base URL in scripts.js
# Should be: http://localhost:8000/api
```

## Next Steps

1. Read [README.md](README.md) for full documentation
2. Review [ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md) for test cases
3. Check [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for architecture

## Common Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# Rebuild after changes
docker-compose up -d --build

# Access MongoDB shell
docker exec -it smartrecruit_mongodb mongosh

# Run tests
bash run_tests.sh

# Seed database
python3 seed_mongodb.py
```

## Development Tips

1. **API Testing**: Use http://localhost:8000/swagger/ for interactive API testing
2. **Frontend**: Edit files in `frontend/` - changes reflect immediately
3. **Backend**: Edit files in `backend/` - restart container or use auto-reload
4. **ML Models**: Stubs are in `ml/` - replace with trained models

## Production Deployment

1. Set strong `SECRET_KEY` and `JWT_SECRET_KEY`
2. Configure MongoDB with authentication
3. Set up HTTPS/TLS
4. Configure email SMTP for OTP
5. Train and deploy actual ML models
6. Set up monitoring and logging
7. Configure backup for MongoDB

---

**Need help?** Check the main [README.md](README.md) for detailed documentation.

