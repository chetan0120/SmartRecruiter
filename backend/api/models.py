"""
MongoDB document models (using pymongo directly).
These are Python dictionaries representing MongoDB documents.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import uuid


class BaseModel:
    """Base model with common fields."""
    
    @staticmethod
    def generate_id() -> str:
        """Generate a unique ID."""
        return str(uuid.uuid4())
    
    @staticmethod
    def get_timestamp() -> str:
        """Get current timestamp in ISO format."""
        return datetime.utcnow().isoformat()


class Candidate(BaseModel):
    """Candidate document model."""
    
    @staticmethod
    def create(
        name: str,
        email: str,
        password_hash: str,
        role: str = 'candidate'
    ) -> Dict[str, Any]:
        """Create a candidate document."""
        return {
            '_id': BaseModel.generate_id(),
            'name': name,
            'email': email,
            'password_hash': password_hash,
            'role': role,
            'resume_parsed': None,
            'skills': [],
            'assessments': [],
            'emotion_summary': {},
            'applications': [],
            'created_at': BaseModel.get_timestamp(),
            'updated_at': BaseModel.get_timestamp(),
        }


class Recruiter(BaseModel):
    """Recruiter document model."""
    
    @staticmethod
    def create(
        name: str,
        email: str,
        password_hash: str,
        company: str,
        role: str = 'recruiter'
    ) -> Dict[str, Any]:
        """Create a recruiter document."""
        return {
            '_id': BaseModel.generate_id(),
            'name': name,
            'email': email,
            'password_hash': password_hash,
            'company': company,
            'role': role,
            'posted_jds': [],
            'created_at': BaseModel.get_timestamp(),
            'updated_at': BaseModel.get_timestamp(),
        }


class JobDescription(BaseModel):
    """Job Description document model."""
    
    @staticmethod
    def create(
        title: str,
        description: str,
        required_skills: List[Dict[str, Any]],
        recruiter_id: str
    ) -> Dict[str, Any]:
        """Create a JD document."""
        return {
            '_id': BaseModel.generate_id(),
            'title': title,
            'description': description,
            'required_skills': required_skills,  # [{skill: str, weight: float}]
            'recruiter_id': recruiter_id,
            'applicants': [],
            'created_at': BaseModel.get_timestamp(),
            'updated_at': BaseModel.get_timestamp(),
        }


class Assessment(BaseModel):
    """Assessment document model."""
    
    @staticmethod
    def create(
        candidate_id: str,
        jd_id: str,
        questions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create an assessment document."""
        return {
            '_id': BaseModel.generate_id(),
            'access_code': BaseModel.generate_id(),
            'candidate_id': candidate_id,
            'jd_id': jd_id,
            'questions': questions,  # [{type: str, text: str, options: List[str]?}]
            'answers': [],
            'grading_summary': {},
            'skill_scores': {},
            'emotion_summaries': {},  # Only numeric metrics, NO raw media
            'timestamp': BaseModel.get_timestamp(),
            'submitted': False,
            'opt_out_ranking': False,
        }


class OTPVerification(BaseModel):
    """OTP verification document model."""
    
    @staticmethod
    def create(email: str, otp: str) -> Dict[str, Any]:
        """Create an OTP verification document."""
        return {
            '_id': BaseModel.generate_id(),
            'email': email,
            'otp': otp,
            'created_at': BaseModel.get_timestamp(),
            'expires_at': None,  # Set expiration (e.g., 10 minutes)
            'verified': False,
        }

