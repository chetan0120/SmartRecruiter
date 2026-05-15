"""
MongoDB database connection and operations.
"""
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError, OperationFailure
from django.conf import settings
import hashlib
import bcrypt
from typing import Dict, List, Any, Optional
from api.models import Candidate, Recruiter, JobDescription, Assessment, OTPVerification


# MongoDB connection
_client = None
_db = None


def get_db():
    """Get MongoDB database instance."""
    global _client, _db
    
    if _db is None:
        try:
            # Check if connection string is provided (for MongoDB Atlas)
            connection_string = getattr(settings, 'MONGODB_CONNECTION_STRING', None)
            
            if connection_string:
                # Use provided connection string (for Atlas)
                _client = MongoClient(connection_string)
                _db = _client[settings.MONGODB_DB]
            elif settings.MONGODB_USER and settings.MONGODB_PASSWORD:
                # Use username/password authentication
                from urllib.parse import quote_plus
                encoded_user = quote_plus(settings.MONGODB_USER)
                encoded_password = quote_plus(settings.MONGODB_PASSWORD)
                connection_string = f"mongodb://{encoded_user}:{encoded_password}@{settings.MONGODB_HOST}:{settings.MONGODB_PORT}/{settings.MONGODB_DB}"
                _client = MongoClient(connection_string)
                _db = _client[settings.MONGODB_DB]
            else:
                # No authentication
                connection_string = f"mongodb://{settings.MONGODB_HOST}:{settings.MONGODB_PORT}/{settings.MONGODB_DB}"
                _client = MongoClient(connection_string)
                _db = _client[settings.MONGODB_DB]
            
            # Test connection
            _client.admin.command('ping')
        except OperationFailure:
            # If authentication fails, fall back to no-auth connection for local dev
            connection_string = f"mongodb://{settings.MONGODB_HOST}:{settings.MONGODB_PORT}/{settings.MONGODB_DB}"
            _client = MongoClient(connection_string)
            _db = _client[settings.MONGODB_DB]
            _client.admin.command('ping')
        except ConnectionFailure as e:
            raise Exception(f"Failed to connect to MongoDB: {str(e)}")
    
    return _db


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))


# Candidate operations
def create_candidate(name: str, email: str, password: str) -> Dict[str, Any]:
    """Create a new candidate."""
    db = get_db()
    password_hash = hash_password(password)
    candidate = Candidate.create(name, email, password_hash)
    
    try:
        db.candidates.insert_one(candidate)
        # Remove password hash from returned document
        candidate.pop('password_hash', None)
        return candidate
    except DuplicateKeyError:
        raise ValueError("Email already exists")


def get_candidate_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Get candidate by email."""
    db = get_db()
    return db.candidates.find_one({'email': email})


def get_candidate_by_id(candidate_id: str) -> Optional[Dict[str, Any]]:
    """Get candidate by ID."""
    db = get_db()
    candidate = db.candidates.find_one({'_id': candidate_id})
    if candidate:
        candidate.pop('password_hash', None)
    return candidate


def update_candidate_resume(candidate_id: str, parsed_data: Dict[str, Any], file_path: str = None) -> bool:
    """Update candidate's parsed resume data permanently."""
    db = get_db()
    
    update_data = {
        'resume_parsed': parsed_data,
        'skills': parsed_data.get('skills', []),
        'experience': parsed_data.get('experience', []),
        'education': parsed_data.get('education', []),
        'updated_at': Candidate.get_timestamp()
    }
    
    # Store file path if provided
    if file_path:
        update_data['resume_file_path'] = file_path
    
    result = db.candidates.update_one(
        {'_id': candidate_id},
        {'$set': update_data}
    )
    return result.modified_count > 0 or result.matched_count > 0


def get_candidate_resume(candidate_id: str) -> Optional[Dict[str, Any]]:
    """Get candidate's resume data."""
    db = get_db()
    candidate = db.candidates.find_one({'_id': candidate_id})
    if not candidate:
        return None
    
    return {
        'skills': candidate.get('skills', []),
        'experience': candidate.get('experience', []),
        'education': candidate.get('education', []),
        'resume_parsed': candidate.get('resume_parsed', {}),
        'resume_file_path': candidate.get('resume_file_path'),
        'updated_at': candidate.get('updated_at')
    }


def clear_candidate_resume(candidate_id: str) -> bool:
    """Clear candidate's resume-related fields and remove stored file path."""
    db = get_db()
    result = db.candidates.update_one(
        {'_id': candidate_id},
        {
            '$set': {
                'resume_parsed': None,
                'skills': [],
                'experience': [],
                'education': [],
                'updated_at': Candidate.get_timestamp(),
            },
            '$unset': {
                'resume_file_path': "",
            }
        }
    )
    return result.modified_count > 0 or result.matched_count > 0


# Recruiter operations
def create_recruiter(name: str, email: str, password: str, company: str) -> Dict[str, Any]:
    """Create a new recruiter."""
    db = get_db()
    password_hash = hash_password(password)
    recruiter = Recruiter.create(name, email, password_hash, company)
    
    try:
        db.recruiters.insert_one(recruiter)
        recruiter.pop('password_hash', None)
        return recruiter
    except DuplicateKeyError:
        raise ValueError("Email already exists")


def get_recruiter_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Get recruiter by email."""
    db = get_db()
    return db.recruiters.find_one({'email': email})


def get_recruiter_by_id(recruiter_id: str) -> Optional[Dict[str, Any]]:
    """Get recruiter by ID."""
    db = get_db()
    recruiter = db.recruiters.find_one({'_id': recruiter_id})
    if recruiter:
        recruiter.pop('password_hash', None)
    return recruiter


# User operations (generic)
def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Get user (candidate or recruiter) by email."""
    candidate = get_candidate_by_email(email)
    if candidate:
        return candidate
    return get_recruiter_by_email(email)


def get_user_by_email_with_password(email: str) -> Optional[Dict[str, Any]]:
    """Get user including password hash (for authentication)."""
    db = get_db()
    candidate = db.candidates.find_one({'email': email})
    if candidate:
        return candidate
    return db.recruiters.find_one({'email': email})


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    """Get user (candidate or recruiter) by ID."""
    candidate = get_candidate_by_id(user_id)
    if candidate:
        return candidate
    return get_recruiter_by_id(user_id)


# Job Description operations
def create_jd(title: str, description: str, required_skills: List[Dict], recruiter_id: str, custom_questions: List[Dict] = None) -> Dict[str, Any]:
    """Create a new job description with custom questions."""
    db = get_db()
    jd = JobDescription.create(title, description, required_skills, recruiter_id)
    
    # Add custom questions if provided
    if custom_questions:
        jd['custom_questions'] = custom_questions
    
    db.job_descriptions.insert_one(jd)
    
    # Add JD to recruiter's posted_jds
    db.recruiters.update_one(
        {'_id': recruiter_id},
        {'$push': {'posted_jds': jd['_id']}}
    )
    
    return jd


def get_jd_by_id(jd_id: str) -> Optional[Dict[str, Any]]:
    """Get JD by ID."""
    db = get_db()
    return db.job_descriptions.find_one({'_id': jd_id})


def get_jds_by_recruiter(recruiter_id: str) -> List[Dict[str, Any]]:
    """Get all JDs posted by a recruiter."""
    db = get_db()
    return list(db.job_descriptions.find({'recruiter_id': recruiter_id}))


def update_jd(jd_id: str, title: str, description: str, required_skills: List[Dict]) -> bool:
    """Update a JD."""
    db = get_db()
    result = db.job_descriptions.update_one(
        {'_id': jd_id},
        {
            '$set': {
                'title': title,
                'description': description,
                'required_skills': required_skills,
                'updated_at': JobDescription.get_timestamp()
            }
        }
    )
    return result.modified_count > 0


# Assessment operations
def create_assessment(candidate_id: str, jd_id: str, questions: List[Dict]) -> Dict[str, Any]:
    """Create a new assessment."""
    db = get_db()
    assessment = Assessment.create(candidate_id, jd_id, questions)
    db.assessments.insert_one(assessment)
    
    # Add assessment to candidate's assessments list
    db.candidates.update_one(
        {'_id': candidate_id},
        {'$push': {'assessments': assessment['_id']}}
    )
    
    return assessment


def get_assessment_by_id(assessment_id: str) -> Optional[Dict[str, Any]]:
    """Get assessment by ID."""
    db = get_db()
    return db.assessments.find_one({'_id': assessment_id})


def submit_assessment(
    assessment_id: str,
    *,
    emotion_summaries: Dict,
    opt_out_ranking: bool = False,
    answers: Optional[List[Any]] = None,
    grading_summary: Optional[Dict[str, Any]] = None,
    time_taken: Optional[int] = None,
) -> bool:
    """Submit an assessment with emotion summaries and optional grading fields."""
    db = get_db()

    set_data: Dict[str, Any] = {
        'emotion_summaries': emotion_summaries,  # Only numeric metrics
        'opt_out_ranking': opt_out_ranking,
        'submitted': True,
        'timestamp': Assessment.get_timestamp(),
    }
    if answers is not None:
        set_data['answers'] = answers
    if grading_summary is not None:
        set_data['grading_summary'] = grading_summary
    if time_taken is not None:
        set_data['time_taken'] = time_taken

    result = db.assessments.update_one(
        {'_id': assessment_id},
        {
            '$set': {
                **set_data
            }
        }
    )
    return result.modified_count > 0


# OTP operations
def create_otp(email: str, otp: str) -> Dict[str, Any]:
    """Create an OTP verification record."""
    db = get_db()
    otp_record = OTPVerification.create(email, otp)
    # Set expiration (10 minutes)
    from datetime import datetime, timedelta
    otp_record['expires_at'] = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
    db.otp_verifications.insert_one(otp_record)
    return otp_record


def verify_otp(email: str, otp: str) -> bool:
    """Verify OTP and mark as verified."""
    db = get_db()
    from datetime import datetime
    otp_record = db.otp_verifications.find_one({
        'email': email,
        'otp': otp,
        'verified': False
    })
    
    if not otp_record:
        return False
    
    # Check expiration
    expires_at = datetime.fromisoformat(otp_record['expires_at'])
    if datetime.utcnow() > expires_at:
        return False
    
    # Mark as verified
    db.otp_verifications.update_one(
        {'_id': otp_record['_id']},
        {'$set': {'verified': True}}
    )
    
    return True


def get_otp(email: str) -> Optional[Dict[str, Any]]:
    """Get OTP record by email (for password reset tokens)."""
    db = get_db()
    return db.otp_verifications.find_one({'email': email, 'verified': False})


def delete_otp(email: str) -> bool:
    """Delete OTP record by email."""
    db = get_db()
    result = db.otp_verifications.delete_many({'email': email})
    return result.deleted_count > 0


def update_user_password(user_id: str, password_hash: str) -> bool:
    """Update user password."""
    db = get_db()
    # Try candidates first
    result = db.candidates.update_one(
        {'_id': user_id},
        {'$set': {'password_hash': password_hash}}
    )
    if result.modified_count > 0:
        return True
    
    # Try recruiters
    result = db.recruiters.update_one(
        {'_id': user_id},
        {'$set': {'password_hash': password_hash}}
    )
    return result.modified_count > 0


# Application operations
def create_application(candidate_id: str, jd_id: str) -> Dict[str, Any]:
    """Create an application with candidate resume data."""
    db = get_db()
    
    # Get candidate data to include resume info
    candidate = db.candidates.find_one({'_id': candidate_id})
    
    application = {
        '_id': Candidate.generate_id(),
        'candidate_id': candidate_id,
        'jd_id': jd_id,
        'status': 'applied',
        'applied_at': Candidate.get_timestamp(),
        'candidate_name': candidate.get('name', 'Unknown') if candidate else 'Unknown',
        'candidate_email': candidate.get('email', '') if candidate else '',
        'candidate_skills': candidate.get('skills', []) if candidate else [],
        'candidate_experience': candidate.get('experience', []) if candidate else [],
        'candidate_education': candidate.get('education', []) if candidate else [],
        'resume_parsed': candidate.get('resume_parsed', {}) if candidate else {},
    }
    
    # Add to candidate's applications
    db.candidates.update_one(
        {'_id': candidate_id},
        {'$push': {'applications': application['_id']}}
    )
    
    # Add to JD's applicants
    db.job_descriptions.update_one(
        {'_id': jd_id},
        {'$push': {'applicants': candidate_id}}
    )
    
    db.applications.insert_one(application)
    return application


def get_candidate_applications(candidate_id: str) -> List[Dict[str, Any]]:
    """Get all applications for a candidate."""
    db = get_db()
    applications = list(db.applications.find({'candidate_id': candidate_id}))
    candidate = db.candidates.find_one({'_id': candidate_id}) or {}
    
    # Enrich with JD details
    for app in applications:
        jd = get_jd_by_id(app['jd_id'])
        if jd:
            app['jd_title'] = jd.get('title')
            try:
                app['match_score'] = calculate_match_score_stub(candidate, jd)
            except Exception:
                app['match_score'] = app.get('match_score')

        # Attach latest assessment (if any) so UI can link to assessment/report
        try:
            a = db.assessments.find_one(
                {'candidate_id': candidate_id, 'jd_id': app.get('jd_id')},
                sort=[('timestamp', -1)],
            )
            if a:
                app['assessment_id'] = a.get('_id')
                app['assessment_access_code'] = a.get('access_code')
                app['assessment_submitted'] = bool(a.get('submitted'))
                app['assessment_result_status'] = a.get('result_status')
                app['assessment_result_reason'] = a.get('result_reason')
        except Exception:
            pass
    
    return applications


def update_application_status(candidate_id: str, jd_id: str, status_value: str) -> int:
    """Update status for applications matching candidate and JD."""
    db = get_db()
    result = db.applications.update_many(
        {'candidate_id': candidate_id, 'jd_id': jd_id},
        {'$set': {'status': status_value}}
    )
    return result.modified_count


def get_candidates_for_jd(jd_id: str, sort_by: str = 'match') -> List[Dict[str, Any]]:
    """Get candidates who applied to a JD, sorted by match score."""
    db = get_db()
    jd = get_jd_by_id(jd_id)
    if not jd:
        return []
    
    applicant_ids = jd.get('applicants', [])
    candidates = list(db.candidates.find({'_id': {'$in': applicant_ids}}))
    
    # Calculate match scores (stub - would use ML model)
    for candidate in candidates:
        candidate['match_score'] = calculate_match_score_stub(candidate, jd)
    
    # Sort
    if sort_by == 'match':
        candidates.sort(key=lambda x: x.get('match_score', 0), reverse=True)
    elif sort_by == 'name':
        candidates.sort(key=lambda x: x.get('name', ''))
    
    # Remove password hashes
    for candidate in candidates:
        candidate.pop('password_hash', None)
    
    return candidates


def calculate_match_score_stub(candidate: Dict, jd: Dict) -> float:
    """Stub function for match score calculation."""
    # This would use the ML matching engine
    # For now, return a simple skill overlap score
    candidate_skills = set(candidate.get('skills', []))
    jd_skills = {s['skill'] for s in jd.get('required_skills', [])}
    
    if not jd_skills:
        return 0.0
    
    overlap = len(candidate_skills & jd_skills) / len(jd_skills)
    return round((overlap) * 100, 2)


def calculate_skill_gaps(candidate: Dict[str, Any], jd: Dict[str, Any]) -> List[str]:
    """Return a list of required skills missing from the candidate (simple overlap)."""
    cand_skills = {
        (s or '').strip().lower()
        for s in (candidate or {}).get('skills', [])
        if isinstance(s, str) and (s or '').strip()
    }

    required = []
    for item in (jd or {}).get('required_skills', []) or []:
        if isinstance(item, dict):
            skill = item.get('skill')
        else:
            skill = item
        if isinstance(skill, str) and skill.strip():
            required.append(skill.strip())

    gaps = [s for s in required if s.lower() not in cand_skills]
    return gaps


# Data deletion (privacy compliance)
def delete_candidate_data(candidate_id: str) -> bool:
    """Delete all candidate data (GDPR compliance)."""
    db = get_db()
    
    # Delete candidate
    db.candidates.delete_one({'_id': candidate_id})
    
    # Delete assessments
    db.assessments.delete_many({'candidate_id': candidate_id})
    
    # Remove from applications
    db.applications.delete_many({'candidate_id': candidate_id})
    
    # Remove from JD applicants
    db.job_descriptions.update_many(
        {},
        {'$pull': {'applicants': candidate_id}}
    )
    
    return True

