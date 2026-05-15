# Frontend Access Guide

## ✅ Frontend Server Started!

The frontend is now running. Here's how to access it:

## 🌐 Access URLs

### Main Pages:
- **Landing Page**: http://localhost:3000/index.html
- **Sign Up**: http://localhost:3000/signup.html
- **Candidate Dashboard**: http://localhost:3000/candidate-dashboard.html
- **Recruiter Dashboard**: http://localhost:3000/recruiter-dashboard.html
- **Assessment**: http://localhost:3000/assessment.html

### Backend API:
- **API Base**: http://127.0.0.1:8000/api/
- **API Docs**: http://127.0.0.1:8000/swagger/
- **Admin**: http://127.0.0.1:8000/admin/

## 🚀 Quick Start

1. **Open your browser** and go to:
   ```
   http://localhost:3000/index.html
   ```

2. **Or use the direct links**:
   - Click on "Sign Up" to create an account
   - Or go directly to: http://localhost:3000/signup.html

## 📱 Testing the Application

### As a Candidate:
1. Go to http://localhost:3000/signup.html
2. Sign up with email: `test@example.com`
3. Check console/email for OTP
4. Verify OTP
5. Access candidate dashboard
6. Upload a resume (PDF/DOCX)
7. View applications and assessments

### As a Recruiter:
1. Sign up as recruiter
2. Go to recruiter dashboard
3. Create a Job Description
4. View matched candidates
5. Check candidate details

## 🔧 If Frontend Doesn't Load

1. **Check if server is running**:
   ```bash
   # In a new terminal
   python start_frontend.py
   ```

2. **Check browser console** (F12) for errors

3. **Verify backend is running**:
   - http://127.0.0.1:8000/swagger/ should work

4. **Check API connection**:
   - Open browser DevTools (F12)
   - Go to Network tab
   - Try an API call
   - Check for CORS errors

## 📝 File Structure

All frontend files are in `frontend/`:
- `index.html` - Landing page
- `signup.html` - Sign up page
- `candidate-dashboard.html` - Candidate interface
- `recruiter-dashboard.html` - Recruiter interface
- `assessment.html` - Assessment page
- `styles.css` - All styles
- `scripts.js` - All JavaScript

## 🎨 Features Available

- ✅ Responsive design
- ✅ Modern animations
- ✅ API integration
- ✅ Resume upload
- ✅ Assessment system
- ✅ Emotion analysis (with consent)
- ✅ Candidate matching
- ✅ JD management

## 🔄 Restart Servers

**Backend**:
```bash
cd backend
python manage.py runserver
```

**Frontend**:
```bash
python start_frontend.py
```

Both should be running now! 🎉

