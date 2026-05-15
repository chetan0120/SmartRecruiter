# Project Structure

Complete file tree for SmartRecruit platform.

```
.
├── frontend/                          # Frontend HTML/CSS/JS files
│   ├── index.html                    # Landing page with hero section
│   ├── signup.html                   # Signup and OTP verification
│   ├── candidate-dashboard.html      # Candidate dashboard
│   ├── recruiter-dashboard.html      # Recruiter dashboard
│   ├── assessment.html               # Assessment page with emotion capture
│   ├── styles.css                    # Global styles with animations
│   └── scripts.js                    # Frontend JavaScript logic
│
├── backend/                           # Django backend
│   ├── api/                          # API application
│   │   ├── __init__.py
│   │   ├── views.py                  # API endpoint views
│   │   ├── models.py                 # MongoDB document models
│   │   ├── serializers.py            # DRF serializers
│   │   ├── urls.py                   # API URL routing
│   │   ├── authentication.py         # JWT authentication
│   │   ├── permissions.py            # Role-based permissions
│   │   ├── db.py                     # MongoDB operations
│   │   ├── resume_parser.py          # Resume parsing logic
│   │   ├── ml_services.py            # ML service wrappers
│   │   └── tests.py                  # Unit tests
│   │
│   ├── smartrecruit/                 # Django project
│   │   ├── __init__.py
│   │   ├── settings.py               # Django settings
│   │   ├── urls.py                   # Root URL config
│   │   └── wsgi.py                   # WSGI config
│   │
│   ├── manage.py                     # Django management script
│   ├── requirements.txt             # Python dependencies
│   └── Dockerfile                    # Backend Docker image
│
├── ml/                                # ML models and stubs
│   ├── __init__.py
│   ├── resume_parser_stub.py         # Resume parser stub
│   ├── emotion_analyzer_stub.py      # Emotion analyzer stub
│   ├── matching_engine_stub.py       # Matching engine stub
│   ├── predict_stub.py               # Example inference script
│   └── models/                       # TensorFlow SavedModel directory
│       └── .gitkeep
│
├── .github/                           # GitHub Actions CI/CD
│   └── workflows/
│       └── ci.yml                    # CI pipeline
│
├── docker-compose.yml                 # Docker Compose configuration
├── seed_data.json                     # MongoDB seed data (10 JDs, 50 candidates)
├── seed_mongodb.py                    # Script to seed MongoDB
├── setup.sh                           # Setup script
├── run_tests.sh                       # Test runner script
├── .gitignore                         # Git ignore rules
├── README.md                          # Main documentation
├── ACCEPTANCE_TESTS.md                # Acceptance test cases
└── PROJECT_STRUCTURE.md               # This file
```

## Key Files Description

### Frontend
- **index.html**: Landing page with parallax hero, features section
- **signup.html**: Signup form with OTP verification flow
- **candidate-dashboard.html**: Candidate dashboard with applications, resume, assessments, skills
- **recruiter-dashboard.html**: Recruiter dashboard with JD CRUD, candidate pipeline, filters
- **assessment.html**: Assessment page with consent modal, emotion capture
- **styles.css**: Modern CSS with animations, responsive design
- **scripts.js**: Frontend logic, API calls, emotion capture

### Backend
- **api/views.py**: All API endpoints (auth, resume, assessment, recruiter, ML, privacy)
- **api/db.py**: MongoDB operations (CRUD for all collections)
- **api/resume_parser.py**: Resume parsing (TF model + rule-based fallback)
- **api/ml_services.py**: ML service wrappers (match scoring, emotion analysis)
- **api/tests.py**: Unit tests (target: ≥80% coverage)

### ML
- **resume_parser_stub.py**: TensorFlow stub for resume parsing
- **emotion_analyzer_stub.py**: Emotion analysis stub (privacy-first)
- **matching_engine_stub.py**: Candidate-JD matching stub with explainability
- **predict_stub.py**: Example usage of all ML models

### DevOps
- **docker-compose.yml**: MongoDB, backend, frontend services
- **backend/Dockerfile**: Backend container image
- **.github/workflows/ci.yml**: CI/CD pipeline (lint, test, build)

### Documentation
- **README.md**: Complete setup guide, API docs, privacy notes
- **ACCEPTANCE_TESTS.md**: Detailed acceptance test cases
- **PROJECT_STRUCTURE.md**: This file

## Data Flow

### Resume Upload Flow
1. Candidate uploads PDF/DOCX → `POST /api/resumes/upload`
2. Backend extracts text → `resume_parser.py`
3. TF model or rule-based parsing → structured JSON
4. Store only parsed data (NO raw text) → MongoDB
5. Return skills, experience, education

### Assessment Flow
1. Candidate starts assessment → `POST /api/assessments/start`
2. Consent modal for emotion analysis
3. Complete questions (MCQ, text, code, emotion)
4. Emotion capture (client-side preferred):
   - Capture video/audio
   - Process with TF.js → extract features
   - DELETE raw media immediately
   - Send only numeric metrics
5. Submit assessment → `POST /api/assessments/{id}/submit`
6. Store emotion summaries (numeric only) → MongoDB

### Matching Flow
1. Recruiter creates JD → `POST /api/recruiter/jds`
2. Candidate applies → creates application
3. Match scoring → `POST /api/ml/score/match`
4. Feature vector: skill_overlap, years_match, assessment_score, recency, emotion_score
5. Return match_score (0-100) + top 3 reasons

## Privacy Architecture

### Data Storage Rules
- ✅ **Stored**: Parsed resume data (skills, experience, education)
- ✅ **Stored**: Numeric emotion metrics (confidence, engagement, positivity)
- ✅ **Stored**: Assessment scores and answers
- ❌ **NOT Stored**: Raw resume text
- ❌ **NOT Stored**: Raw video frames
- ❌ **NOT Stored**: Raw audio

### Privacy Enforcement
- Client-side emotion processing (preferred)
- Server-side: delete raw media immediately after feature extraction
- Validation: API rejects emotion summaries with non-numeric fields
- Audit: Privacy operations logged (if enabled)

## Security

- JWT authentication
- Role-based access control (candidate, recruiter, admin)
- Password hashing (bcrypt)
- Input validation
- CORS configuration
- TLS/HTTPS in production

## Testing

- Unit tests: `backend/api/tests.py`
- Test runner: `./run_tests.sh`
- CI/CD: `.github/workflows/ci.yml`
- Acceptance tests: `ACCEPTANCE_TESTS.md`

