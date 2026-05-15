# Acceptance Tests

This document outlines the acceptance tests that must pass for the SmartRecruit MVP.

## Test 1: Signup + OTP Verification Flow

### Steps:
1. Navigate to signup page
2. Fill in signup form (name, email, password, role)
3. Submit form
4. Receive OTP via email (check console in development)
5. Enter OTP code
6. Verify OTP

### Expected Results:
- ✅ User receives OTP email
- ✅ OTP verification succeeds
- ✅ JWT token is returned
- ✅ User is redirected to appropriate dashboard (candidate/recruiter)

### API Calls:
```bash
POST /api/auth/signup
{
  "name": "Test User",
  "email": "test@example.com",
  "password": "testpass123",
  "role": "candidate"
}

POST /api/auth/verify-otp
{
  "email": "test@example.com",
  "otp": "123456"
}
```

---

## Test 2: Resume Upload and Parsing

### Steps:
1. Login as candidate
2. Navigate to Resume section
3. Upload a PDF or DOCX resume
4. Wait for parsing to complete

### Expected Results:
- ✅ Resume is uploaded successfully
- ✅ Parsed JSON is returned with:
  - `skills`: Array of extracted skills
  - `experience`: Array of experience entries
  - `education`: Array of education entries
- ✅ Raw resume text is NOT stored in database
- ✅ Only structured parsed data is stored

### API Call:
```bash
POST /api/resumes/upload
Content-Type: multipart/form-data
Authorization: Bearer <token>

file: <resume.pdf>
```

### Sample Response:
```json
{
  "skills": ["Python", "Django", "PostgreSQL"],
  "experience": [
    {
      "period": "2020-2023",
      "description": "Senior Developer at TechCorp"
    }
  ],
  "education": [
    {
      "degree": "Bachelor",
      "description": "BS Computer Science"
    }
  ]
}
```

---

## Test 3: Assessment with Emotion Analysis

### Steps:
1. Candidate starts an assessment
2. Consent modal appears for emotion analysis
3. Candidate opts in/out
4. Complete assessment questions (including emotion capture if consented)
5. Submit assessment

### Expected Results:
- ✅ Consent modal appears before emotion capture
- ✅ Candidate can opt-out of emotion analysis for ranking
- ✅ Emotion metrics are captured (if consented):
  - `confidence`: 0-1
  - `engagement`: 0-1
  - `positivity`: 0-1
- ✅ **NO raw video/audio is stored**
- ✅ Only numeric emotion summaries are sent to server
- ✅ Assessment is submitted successfully

### Privacy Checks:
- ✅ Raw video frames are NOT in database
- ✅ Raw audio is NOT in database
- ✅ Only `emotion_summaries` with numeric values are stored
- ✅ If server-side processing used, raw media deleted immediately

### API Calls:
```bash
POST /api/assessments/start
{
  "jd_id": "jd123"
}

POST /api/assessments/{id}/submit
{
  "emotion_summaries": {
    "0": {
      "confidence": 0.8,
      "engagement": 0.7,
      "positivity": 0.75
    }
  },
  "opt_out_ranking": false
}
```

---

## Test 4: JD Creation and Candidate Matching

### Steps:
1. Login as recruiter
2. Create a new Job Description
3. Add required skills with weights
4. View candidates who match the JD
5. Check match scores and explainability

### Expected Results:
- ✅ JD is created successfully
- ✅ Candidates are auto-matched to JD
- ✅ Match scores are calculated (0-100)
- ✅ Top 3 explainable reasons are provided:
  - Skill alignment
  - Assessment performance
  - Other relevant factors
- ✅ Candidates can be filtered by skill and sorted by match %

### API Calls:
```bash
POST /api/recruiter/jds
{
  "title": "Senior Python Developer",
  "description": "We need an experienced Python developer...",
  "required_skills": [
    {"skill": "Python", "weight": 1.0},
    {"skill": "Django", "weight": 0.9}
  ]
}

GET /api/recruiter/candidates?jd=jd123&sort=match

POST /api/ml/score/match
{
  "candidate_id": "candidate123",
  "jd_id": "jd123"
}
```

### Sample Match Response:
```json
{
  "match_score": 85.5,
  "reasons": [
    "Strong skill alignment with job requirements",
    "Excellent assessment performance",
    "High engagement and positivity in assessments"
  ]
}
```

---

## Test 5: Data Deletion (GDPR Compliance)

### Steps:
1. Login as candidate
2. Call data deletion endpoint
3. Verify data is removed

### Expected Results:
- ✅ All candidate data is deleted:
  - Candidate profile
  - Assessments
  - Applications
  - Emotion summaries
- ✅ Candidate is removed from JD applicant lists
- ✅ Response confirms deletion
- ✅ Data cannot be recovered

### API Call:
```bash
DELETE /api/user/delete-data
Authorization: Bearer <token>
```

### Expected Response:
```json
{
  "message": "Data deleted successfully"
}
```

### Verification:
- Query MongoDB to confirm:
  - Candidate document deleted
  - Assessments deleted
  - Applications deleted
  - JD applicants list updated

---

## Running Acceptance Tests

### Manual Testing:
1. Start services: `docker-compose up -d`
2. Follow each test case above
3. Verify expected results

### Automated Testing (Future):
- E2E tests with Selenium/Playwright
- API integration tests
- Privacy compliance tests

---

## Test Coverage Requirements

- **Backend Unit Tests**: ≥80% coverage for core endpoints
- **API Integration Tests**: All endpoints tested
- **Privacy Tests**: Verify no raw media storage
- **Security Tests**: Authentication, authorization, input validation

---

## Notes

- All tests should be run in a clean environment
- Use test data from `seed_data.json` for consistency
- Privacy tests are critical—verify no raw media is ever stored
- Performance: Match scoring should respond in <300ms under light load

