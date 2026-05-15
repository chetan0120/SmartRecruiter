# How to Start the Frontend

## 🚀 Quick Start Options

### Option 1: Python HTTP Server (Easiest)

```bash
python start_frontend.py
```

This will:
- Start a server on http://localhost:3000
- Automatically open your browser
- Serve all frontend files

### Option 2: Manual Python Server

```bash
cd frontend
python -m http.server 3000
```

Then open: http://localhost:3000/index.html

### Option 3: Using Docker

```bash
docker-compose up frontend
```

### Option 4: Open Directly in Browser

You can also open the HTML files directly:
- `frontend/index.html`
- `frontend/signup.html`
- etc.

**Note**: Opening directly may have CORS issues with API calls. Use a server for best results.

## 📄 Available Pages

Once the frontend server is running:

- **Landing Page**: http://localhost:3000/index.html
- **Sign Up**: http://localhost:3000/signup.html
- **Candidate Dashboard**: http://localhost:3000/candidate-dashboard.html
- **Recruiter Dashboard**: http://localhost:3000/recruiter-dashboard.html
- **Assessment**: http://localhost:3000/assessment.html

## 🔗 Backend Connection

Make sure the backend is running on http://127.0.0.1:8000

The frontend JavaScript is configured to connect to:
- API Base: `http://localhost:8000/api`

You can change this in `frontend/scripts.js`:
```javascript
const API_BASE_URL = 'http://localhost:8000/api';
```

## 🎯 Complete Setup

To run both backend and frontend:

**Terminal 1 (Backend)**:
```bash
cd backend
python manage.py runserver
```

**Terminal 2 (Frontend)**:
```bash
python start_frontend.py
```

Or use the script:
```bash
bash start_all.sh
```

## ✅ Verify Everything Works

1. Backend running: http://127.0.0.1:8000/swagger/
2. Frontend running: http://localhost:3000/index.html
3. Try signing up from the frontend
4. Check browser console for any errors

## 🐛 Troubleshooting

### CORS Errors
- Make sure backend CORS settings allow `http://localhost:3000`
- Check `backend/smartrecruit/settings.py` CORS_ALLOWED_ORIGINS

### API Connection Failed
- Verify backend is running on port 8000
- Check `frontend/scripts.js` API_BASE_URL
- Check browser console for errors

### Port Already in Use
- Change PORT in `start_frontend.py` to a different port (e.g., 3001)
- Or stop the process using port 3000

