"""
Unit tests for API endpoints.
Target: ≥80% core coverage
"""
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
import json
from unittest.mock import patch, MagicMock
from api import db


class AuthenticationTests(TestCase):
    """Tests for authentication endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.signup_url = '/api/auth/signup'
        self.verify_url = '/api/auth/verify-otp'
    
    def test_signup_candidate(self):
        """Test candidate signup."""
        data = {
            'name': 'Test Candidate',
            'email': 'test@example.com',
            'password': 'testpass123',
            'role': 'candidate'
        }
        
        with patch('api.views.send_mail') as mock_mail:
            response = self.client.post(
                self.signup_url,
                data=json.dumps(data),
                content_type='application/json'
            )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('message', response.data)
        self.assertIn('user_id', response.data)
    
    def test_signup_recruiter(self):
        """Test recruiter signup."""
        data = {
            'name': 'Test Recruiter',
            'email': 'recruiter@example.com',
            'password': 'testpass123',
            'role': 'recruiter',
            'company': 'Test Company'
        }
        
        with patch('api.views.send_mail') as mock_mail:
            response = self.client.post(
                self.signup_url,
                data=json.dumps(data),
                content_type='application/json'
            )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
    def test_signup_missing_fields(self):
        """Test signup with missing required fields."""
        data = {
            'name': 'Test',
            'email': 'test@example.com'
            # Missing password and role
        }
        
        response = self.client.post(
            self.signup_url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_verify_otp(self):
        """Test OTP verification."""
        # First signup
        signup_data = {
            'name': 'Test User',
            'email': 'test@example.com',
            'password': 'testpass123',
            'role': 'candidate'
        }
        
        with patch('api.views.send_mail'):
            self.client.post(
                self.signup_url,
                data=json.dumps(signup_data),
                content_type='application/json'
            )
        
        # Mock OTP verification
        with patch('api.db.verify_otp', return_value=True):
            with patch('api.db.get_user_by_email') as mock_get_user:
                mock_get_user.return_value = {
                    '_id': 'user123',
                    'email': 'test@example.com',
                    'role': 'candidate'
                }
                
                verify_data = {
                    'email': 'test@example.com',
                    'otp': '123456'
                }
                
                response = self.client.post(
                    self.verify_url,
                    data=json.dumps(verify_data),
                    content_type='application/json'
                )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)


class ResumeUploadTests(TestCase):
    """Tests for resume upload endpoint."""
    
    def setUp(self):
        self.client = APIClient()
        self.upload_url = '/api/resumes/upload'
        # Mock authenticated user
        self.user = {
            '_id': 'candidate123',
            'email': 'test@example.com',
            'role': 'candidate'
        }
    
    def test_upload_resume_authenticated(self):
        """Test resume upload with authentication."""
        self.client.force_authenticate(user=self.user)
        
        # Create a mock file
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        file_content = b'%PDF-1.4\nMock PDF content'
        file = SimpleUploadedFile('resume.pdf', file_content, content_type='application/pdf')
        
        with patch('api.views.parse_resume') as mock_parse:
            mock_parse.return_value = {
                'skills': ['Python', 'Django'],
                'experience': [],
                'education': []
            }
            
            with patch('api.db.update_candidate_resume') as mock_update:
                response = self.client.post(
                    self.upload_url,
                    {'resume': file},
                    format='multipart'
                )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('skills', response.data)
    
    def test_upload_resume_unauthenticated(self):
        """Test resume upload without authentication."""
        response = self.client.post(self.upload_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_upload_resume_no_file(self):
        """Test resume upload without file."""
        self.client.force_authenticate(user=self.user)
        
        response = self.client.post(self.upload_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AssessmentTests(TestCase):
    """Tests for assessment endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.user = {
            '_id': 'candidate123',
            'email': 'test@example.com',
            'role': 'candidate'
        }
    
    def test_start_assessment(self):
        """Test starting an assessment."""
        self.client.force_authenticate(user=self.user)
        
        data = {'jd_id': 'jd123'}
        
        with patch('api.db.get_jd_by_id') as mock_get_jd:
            mock_get_jd.return_value = {
                '_id': 'jd123',
                'title': 'Test JD',
                'required_skills': []
            }
            
            with patch('api.db.create_assessment') as mock_create:
                mock_create.return_value = {
                    '_id': 'assess123',
                    'candidate_id': 'candidate123',
                    'jd_id': 'jd123',
                    'questions': []
                }
                
                response = self.client.post(
                    '/api/assessments/start',
                    data=json.dumps(data),
                    content_type='application/json'
                )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
    def test_submit_assessment(self):
        """Test submitting an assessment."""
        self.client.force_authenticate(user=self.user)
        
        assessment_id = 'assess123'
        data = {
            'emotion_summaries': {
                '0': {
                    'confidence': 0.8,
                    'engagement': 0.7,
                    'positivity': 0.75
                }
            },
            'opt_out_ranking': False
        }
        
        with patch('api.db.get_assessment_by_id') as mock_get:
            mock_get.return_value = {
                '_id': assessment_id,
                'candidate_id': 'candidate123',
                'jd_id': 'jd123',
                'questions': []
            }
            
            with patch('api.db.submit_assessment') as mock_submit:
                response = self.client.post(
                    f'/api/assessments/{assessment_id}/submit',
                    data=json.dumps(data),
                    content_type='application/json'
                )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class RecruiterTests(TestCase):
    """Tests for recruiter endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.user = {
            '_id': 'recruiter123',
            'email': 'recruiter@example.com',
            'role': 'recruiter'
        }
    
    def test_create_jd(self):
        """Test creating a job description."""
        self.client.force_authenticate(user=self.user)
        
        data = {
            'title': 'Test JD',
            'description': 'Test description',
            'required_skills': [
                {'skill': 'Python', 'weight': 1.0}
            ]
        }
        
        with patch('api.db.create_jd') as mock_create:
            mock_create.return_value = {
                '_id': 'jd123',
                'title': 'Test JD',
                'description': 'Test description',
                'required_skills': data['required_skills'],
                'recruiter_id': 'recruiter123'
            }
            
            response = self.client.post(
                '/api/recruiter/jds',
                data=json.dumps(data),
                content_type='application/json'
            )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
    def test_get_candidates(self):
        """Test getting candidates list."""
        self.client.force_authenticate(user=self.user)
        
        with patch('api.db.get_candidates_for_jd') as mock_get:
            mock_get.return_value = [
                {
                    '_id': 'candidate123',
                    'name': 'Test Candidate',
                    'email': 'test@example.com',
                    'skills': ['Python'],
                    'match_score': 85.0
                }
            ]
            
            response = self.client.get('/api/recruiter/candidates?jd=jd123')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)


class MLTests(TestCase):
    """Tests for ML endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.user = {
            '_id': 'user123',
            'email': 'test@example.com',
            'role': 'candidate'
        }
    
    def test_match_score(self):
        """Test match scoring endpoint."""
        self.client.force_authenticate(user=self.user)
        
        data = {
            'candidate_id': 'candidate123',
            'jd_id': 'jd123'
        }
        
        with patch('api.db.get_candidate_by_id') as mock_candidate:
            mock_candidate.return_value = {
                '_id': 'candidate123',
                'skills': ['Python', 'Django']
            }
            
            with patch('api.db.get_jd_by_id') as mock_jd:
                mock_jd.return_value = {
                    '_id': 'jd123',
                    'required_skills': [
                        {'skill': 'Python', 'weight': 1.0}
                    ]
                }
                
                with patch('api.views.score_match') as mock_score:
                    mock_score.return_value = (85.0, ['Strong skill match'])
                    
                    response = self.client.post(
                        '/api/ml/score/match',
                        data=json.dumps(data),
                        content_type='application/json'
                    )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('match_score', response.data)
        self.assertIn('reasons', response.data)


class PrivacyTests(TestCase):
    """Tests for privacy compliance."""
    
    def setUp(self):
        self.client = APIClient()
        self.user = {
            '_id': 'candidate123',
            'email': 'test@example.com',
            'role': 'candidate'
        }
    
    def test_delete_user_data(self):
        """Test data deletion endpoint."""
        self.client.force_authenticate(user=self.user)
        
        with patch('api.db.delete_candidate_data') as mock_delete:
            mock_delete.return_value = True
            
            response = self.client.delete('/api/user/delete-data')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_emotion_summary_no_raw_media(self):
        """Test that emotion summaries don't contain raw media."""
        self.client.force_authenticate(user=self.user)
        
        # Try to submit with invalid fields (simulating raw media)
        data = {
            'emotion_summaries': {
                '0': {
                    'confidence': 0.8,
                    'engagement': 0.7,
                    'positivity': 0.75,
                    'raw_video': 'should_not_be_here'  # Invalid field
                }
            }
        }
        
        with patch('api.db.get_assessment_by_id') as mock_get:
            mock_get.return_value = {
                '_id': 'assess123',
                'candidate_id': 'candidate123',
                'jd_id': 'jd123'
            }
            
            response = self.client.post(
                '/api/assessments/assess123/submit',
                data=json.dumps(data),
                content_type='application/json'
            )
        
        # Should reject invalid fields
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

