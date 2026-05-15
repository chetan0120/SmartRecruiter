# Smart Recruitment Platform

A production-grade web MVP that automates candidate–JD matching using ATS parsing and TensorFlow emotion analysis. Built with privacy-first principles—never storing raw audio/video.

## 🎯 Project Overview

SmartRecruit is a full-stack recruitment platform that:
- **Parses resumes** using ATS (Applicant Tracking System) technology
- **Analyzes emotions** from candidate assessments (privacy-preserving)
- **Matches candidates** to job descriptions using ML-powered ranking
- **Provides explainable insights** for recruiters

## 🏗️ Tech Stack

- **Frontend**: HTML5, CSS3, Vanilla JavaScript (ES6+)
- **Backend**: Python Django + Django REST Framework
- **ML**: TensorFlow (resume parsing, emotion analysis, matching)
- **Database**: MongoDB
- **DevOps**: Docker + Docker Compose, GitHub Actions CI/CD

## 📁 Project Structure

```
.
├── frontend/              # Frontend HTML/CSS/JS files
│   ├── index.html        # Landing page
│   ├── signup.html       # Signup/OTP page
│   ├── candidate-dashboard.html
│   ├── recruiter-dashboard.html
│   ├── assessment.html
│   ├── styles.css
│   └── scripts.js
├── backend/              # Django backend
│   ├── api/              # API app
│   │   ├── views.py      # API endpoints
│   │   ├── models.py      # MongoDB document models
│   │   ├── serializers.py
│   │   ├── db.py         # Database operations
│   │   ├── resume_parser.py
│   │   └── ml_services.py
│   ├── smartrecruit/     # Django project settings
│   ├── requirements.txt
│   └── Dockerfile
├── ml/                   # ML models and stubs
│   ├── resume_parser_stub.py
│   ├── emotion_analyzer_stub.py
│   ├── matching_engine_stub.py
│   └── predict_stub.py
├── docker-compose.yml
├── seed_data.json        # MongoDB seed data
├── run_tests.sh          # Test runner script
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- MongoDB (or use Docker)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd smart-recruitment-platform
   ```

2. **Configure environment variables**
   ```bash
   cd backend
   cp .env.example .env
   # Edit .env with your settings
   ```

3. **Start services with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Seed MongoDB (optional)**
   ```bash
   # Use mongoimport or a script to load seed_data.json
   docker exec -i smartrecruit_mongodb mongoimport --db smartrecruit --collection job_descriptions --file seed_data.json
   ```

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/swagger/

### Local Development (without Docker)

1. **Backend setup**
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   python manage.py runserver
   ```

2. **MongoDB setup**
   ```bash
   # Install MongoDB locally or use Docker
   docker run -d -p 27017:27017 --name mongodb mongo:7.0
   ```

3. **Frontend**
   ```bash
   # Serve with any static file server
   cd frontend
   python -m http.server 3000
   ```

## 📡 API Endpoints

### Authentication
- `POST /api/auth/signup` - Sign up (sends OTP)
- `POST /api/auth/verify-otp` - Verify OTP and get JWT token

### Resume
- `POST /api/resumes/upload` - Upload and parse resume (returns structured JSON)

### Assessments
- `POST /api/assessments/start` - Start a new assessment
- `GET /api/assessments/{id}` - Get assessment details
- `POST /api/assessments/{id}/submit` - Submit assessment with emotion summaries

### Candidate
- `GET /api/candidates/applications` - Get candidate's applications

### Recruiter
- `GET /api/recruiter/jds` - List JDs
- `POST /api/recruiter/jds` - Create JD
- `GET /api/recruiter/jds/{id}` - Get JD details
- `PUT /api/recruiter/jds/{id}` - Update JD
- `DELETE /api/recruiter/jds/{id}` - Delete JD
- `GET /api/recruiter/candidates` - Get candidates (with filters)
- `GET /api/recruiter/candidates/{id}` - Get candidate details

### ML Services
- `POST /api/ml/score/match` - Score candidate-JD match
- `POST /api/ml/score/emotion` - Score emotion (server-side, if used)

### Privacy
- `DELETE /api/user/delete-data` - Delete user data (GDPR compliance)

**Full API documentation**: http://localhost:8000/swagger/

## 🔒 Privacy & Security

### Privacy-First Design

1. **No Raw Media Storage**
   - Raw audio/video is **never stored** in the database
   - If server-side processing is used, raw media is deleted immediately after feature extraction
   - Only numeric emotion metrics (confidence, engagement, positivity) are stored

2. **Client-Side Processing (Preferred)**
   - Frontend uses TensorFlow.js for emotion analysis
   - Only numeric summaries are sent to the server
   - No raw frames/audio leave the client

3. **Explicit Consent**
   - Users must opt-in for emotion analysis
   - Users can opt-out of emotion data for recruitment ranking
   - Clear consent modals explain privacy implications

4. **Data Deletion**
   - `DELETE /api/user/delete-data` endpoint for GDPR compliance
   - Removes all candidate data, assessments, and applications

### Security Measures

- **TLS/HTTPS**: Required in production
- **Encryption at Rest**: MongoDB encryption enabled
- **JWT Authentication**: Secure token-based auth
- **Role-Based Access Control**: Candidate, Recruiter, Admin roles
- **Input Validation**: All API inputs validated
- **Audit Logging**: Privacy operations logged (if enabled)

## 🧪 Testing

### Run Tests

```bash
./run_tests.sh
```

This script:
- Runs backend unit tests (target: ≥80% coverage)
- Runs linter (flake8)
- Checks code formatting (black)
- Verifies ML stubs

### Manual Testing

1. **Signup Flow**
   - Sign up as candidate/recruiter
   - Verify OTP
   - Check JWT token received

2. **Resume Upload**
   - Upload PDF/DOCX resume
   - Verify parsed JSON returned (skills, experience, education)
   - Verify raw text not stored

3. **Assessment**
   - Start assessment
   - Complete questions (including emotion capture if consented)
   - Submit assessment
   - Verify only numeric emotion metrics stored

4. **Matching**
   - Recruiter creates JD
   - Candidates apply
   - Verify match scores and explainability reasons

5. **Data Deletion**
   - Call `DELETE /api/user/delete-data`
   - Verify all candidate data removed

## 📊 Data Model (MongoDB)

### Collections

- **candidates**: Candidate profiles, skills, assessments, applications
- **recruiters**: Recruiter profiles, posted JDs
- **job_descriptions**: JDs with required skills and applicants
- **assessments**: Assessment questions, skill scores, emotion summaries (numeric only)
- **applications**: Candidate-JD application records
- **otp_verifications**: OTP codes for email verification

See `seed_data.json` for example documents.

## 🤖 ML Models

### Resume Parser
- **Location**: `ml/resume_parser_stub.py`
- **Type**: TensorFlow SavedModel (stub provided)
- **Input**: Resume text
- **Output**: Structured JSON (skills, experience, education)

### Emotion Analyzer
- **Location**: `ml/emotion_analyzer_stub.py`
- **Type**: TensorFlow SavedModel or TensorFlow.js (client-side preferred)
- **Input**: Video frames and/or audio
- **Output**: Numeric metrics (confidence, engagement, positivity)
- **Privacy**: Raw media deleted immediately after feature extraction

### Matching Engine
- **Location**: `ml/matching_engine_stub.py`
- **Type**: Ranking model (LightGBM or TF DNN)
- **Input**: Feature vector (skill_overlap, years_match, assessment_score, recency, emotion_score)
- **Output**: Match score (0-100) + top 3 explainable reasons

### Running ML Stubs

```bash
cd ml
python predict_stub.py
```

## 🐳 Docker

### Build and Run

```bash
docker-compose up -d
```

### Services

- **mongodb**: MongoDB database (port 27017)
- **backend**: Django API server (port 8000)
- **frontend**: Nginx serving static files (port 3000)

### Environment Variables

Set in `docker-compose.yml` or `.env`:
- `MONGODB_HOST`, `MONGODB_PORT`, `MONGODB_DB`
- `SECRET_KEY`, `JWT_SECRET_KEY`
- `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`

## 📝 Acceptance Tests

The following acceptance tests must pass:

1. ✅ **Signup + OTP Verification**
   - User signs up → receives OTP email → verifies OTP → receives JWT token

2. ✅ **Resume Upload**
   - Candidate uploads PDF/DOCX → backend parses → returns structured JSON with skills

3. ✅ **Assessment with Emotion**
   - Candidate completes assessment → emotion analysis (numeric only) → no raw media stored

4. ✅ **JD Matching**
   - Recruiter posts JD → candidates auto-matched → match scores with explainability

5. ✅ **Data Deletion**
   - Candidate requests deletion → all data removed (GDPR compliance)

## 🚧 Known Limitations (MVP)

- ML models are stubs (need training data and model development)
- Email OTP uses console backend in development (configure SMTP for production)
- Frontend uses localStorage for auth (consider httpOnly cookies in production)
- No real-time notifications (email/in-app notifications stubbed)
- Assessment questions are hardcoded (should be dynamic based on JD)

## 🔮 Future Enhancements

- Train and deploy actual TensorFlow models
- Real-time notifications (WebSockets)
- Advanced filtering and search
- Interview scheduling
- Analytics dashboard
- Multi-language support
- Mobile app (React Native)

## 📄 License

[Specify your license]

## 👥 Contributors

[Add contributors]

## 📧 Contact

[Add contact information]

---

**Privacy Note**: This platform is designed with privacy-first principles. Raw audio/video is never stored. Only derived numeric metrics are retained. Users can opt-out of emotion analysis for ranking purposes. All data deletion requests are honored for GDPR compliance.

