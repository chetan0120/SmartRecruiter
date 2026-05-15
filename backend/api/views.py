"""
API Views for SmartRecruit.
"""
import os
from django.utils.text import get_valid_filename
from django.http import FileResponse, HttpResponse
import jwt
import random
import string
from datetime import datetime
import csv
from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from api import db
from api.serializers import (
    CandidateSerializer, RecruiterSerializer, JobDescriptionSerializer,
    AssessmentSerializer, SignupSerializer, OTPVerifySerializer, LoginSerializer,
    ResumeUploadSerializer, MatchScoreSerializer, EmotionScoreSerializer
)
from api.permissions import IsRecruiter, IsCandidate
from api.resume_parser import parse_resume
from api.ml_services import score_match, score_emotion
from api.db import verify_password, get_user_by_email_with_password, create_application, update_application_status
from api.email_services import (
    send_otp_verification,
    send_account_created,
    send_password_reset,
    send_interview_invitation,
    send_assessment_invitation,
    send_application_status_update,
    send_offer_letter,
    send_recruiter_welcome,
    send_application_confirmation,
    send_new_application_alert,
    send_assessment_results
)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    """Signup endpoint with OTP verification."""
    serializer = SignupSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    email = data['email']
    password = data['password']
    role = data['role']
    
    # Check if user already exists
    existing_user = db.get_user_by_email(email)
    if existing_user:
        return Response(
            {'message': 'Email already registered'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Generate OTP
    otp = ''.join(random.choices(string.digits, k=6))
    
    # Store OTP
    db.create_otp(email, otp)
    
    # Send OTP email (HTML)
    try:
        send_otp_verification(email, otp, minutes_valid=10)
    except Exception as e:
        # In development, don't block signup if email credentials are missing
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send OTP email: {e}")
        else:
            return Response(
                {'message': 'Failed to send OTP email'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    # Create user (but don't activate until OTP verified)
    if role == 'candidate':
        user = db.create_candidate(data['name'], email, password)
    elif role == 'recruiter':
        company = data.get('company', '')
        if not company:
            return Response(
                {'message': 'Company is required for recruiters'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user = db.create_recruiter(data['name'], email, password, company)
    else:
        return Response(
            {'message': 'Invalid role'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    resp_payload = {
        'message': 'OTP sent to email',
        'user_id': user['_id']
    }
    # For local development, include OTP in response to allow manual entry
    if settings.DEBUG:
        resp_payload['debug_otp'] = otp
    return Response(resp_payload, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def verify_otp(request):
    """Verify OTP and return JWT token."""
    serializer = OTPVerifySerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    email = serializer.validated_data['email']
    otp = serializer.validated_data['otp']
    
    # Verify OTP
    if not db.verify_otp(email, otp):
        return Response(
            {'message': 'Invalid or expired OTP'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get user
    user = db.get_user_by_email(email)
    if not user:
        return Response(
            {'message': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Generate JWT token
    token = jwt.encode(
        {
            'user_id': user['_id'],
            'email': user['email'],
            'role': user['role']
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    # Remove sensitive fields
    user.pop('password_hash', None)
    
    # Send Account Created email on successful verification (non-blocking)
    try:
        dashboard_link = (
            'http://127.0.0.1:8000/recruiter-dashboard.html'
            if user.get('role') == 'recruiter'
            else 'http://127.0.0.1:8000/candidate-dashboard.html'
        )
        send_account_created(user.get('email'), user.get('name', 'User'), dashboard_link)
    except Exception as e:
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send Account Created email: {e}")

    return Response({
        'token': token,
        'user': user
    }, status=status.HTTP_200_OK)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Email/password login."""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    email = serializer.validated_data['email']
    password = serializer.validated_data['password']

    user = get_user_by_email_with_password(email)
    if not user or 'password_hash' not in user:
        return Response({'message': 'Invalid credentials'}, status=status.HTTP_403_FORBIDDEN)

    if not verify_password(password, user['password_hash']):
        return Response({'message': 'Invalid credentials'}, status=status.HTTP_403_FORBIDDEN)

    token = jwt.encode(
        {
            'user_id': user['_id'],
            'email': user['email'],
            'role': user['role']
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    user.pop('password_hash', None)

    return Response({
        'token': token,
        'user': user
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsCandidate])
def upload_resume(request):
    """Upload and parse resume."""
    if 'resume' not in request.FILES:
        return Response(
            {'message': 'No file provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    uploaded = request.FILES['resume']
    candidate_id = request.user['_id']

    try:
        existing = db.get_candidate_resume(candidate_id) or {}
        old_rel = existing.get('resume_file_path')
        if old_rel:
            old_full = os.path.join(settings.MEDIA_ROOT, old_rel)
            if os.path.exists(old_full):
                try:
                    os.remove(old_full)
                except Exception:
                    pass

        safe_name = get_valid_filename(os.path.basename(uploaded.name))
        ext = os.path.splitext(safe_name)[1].lower()
        if ext not in ('.pdf', '.doc', '.docx'):
            return Response(
                {'message': 'Unsupported file type'},
                status=status.HTTP_400_BAD_REQUEST
            )

        dir_path = os.path.join(settings.MEDIA_ROOT, 'resumes', candidate_id)
        os.makedirs(dir_path, exist_ok=True)

        file_path = os.path.join(dir_path, safe_name)
        with open(file_path, 'wb+') as dest:
            for chunk in uploaded.chunks():
                dest.write(chunk)

        rel_path = os.path.relpath(file_path, settings.MEDIA_ROOT).replace('\\', '/')

        with open(file_path, 'rb') as f:
            parsed_data = parse_resume(f)

        db.update_candidate_resume(candidate_id, parsed_data, file_path=rel_path)

        serializer = ResumeUploadSerializer(parsed_data)
        resp = dict(serializer.data)
        resp['resume_url'] = request.build_absolute_uri(settings.MEDIA_URL + rel_path)
        return Response(resp, status=status.HTTP_200_OK)
    except Exception as e:
        return Response(
            {'message': f'Resume parsing failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def get_assessment(request, assessment_id):
    """Get assessment details."""
    assessment = db.get_assessment_by_id(assessment_id)
    if not assessment:
        return Response(
            {'message': 'Assessment not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    code = request.query_params.get('code')
    user = getattr(request, 'user', None)
    authed_candidate = isinstance(user, dict) and user.get('role') == 'candidate'

    authorized = False
    if authed_candidate and assessment.get('candidate_id') == user.get('_id'):
        authorized = True
    elif code and assessment.get('access_code') and code == assessment.get('access_code'):
        authorized = True

    if not authorized:
        return Response({'message': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = AssessmentSerializer(assessment)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsCandidate])
def get_my_resume(request):
    data = db.get_candidate_resume(request.user['_id'])
    if not data or (not data.get('resume_file_path') and not data.get('resume_parsed') and not data.get('skills')):
        return Response({'message': 'No resume uploaded yet'}, status=status.HTTP_404_NOT_FOUND)

    resume_url = None
    p = data.get('resume_file_path')
    if p:
        resume_url = request.build_absolute_uri(settings.MEDIA_URL + p.replace('\\', '/'))

    return Response({
        'skills': data.get('skills', []),
        'experience': data.get('experience', []),
        'education': data.get('education', []),
        'updated_at': data.get('updated_at'),
        'resume_url': resume_url,
    }, status=status.HTTP_200_OK)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsCandidate])
def delete_my_resume(request):
    candidate_id = request.user['_id']
    data = db.get_candidate_resume(candidate_id) or {}
    rel = data.get('resume_file_path')

    if rel:
        full_path = os.path.join(settings.MEDIA_ROOT, rel)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass

    db.clear_candidate_resume(candidate_id)
    return Response({'message': 'Resume deleted'}, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsCandidate])
def start_assessment(request):
    """Start a new assessment."""
    jd_id = request.data.get('jd_id')
    if not jd_id:
        return Response(
            {'message': 'jd_id is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get JD to create questions
    jd = db.get_jd_by_id(jd_id)
    if not jd:
        return Response(
            {'message': 'Job description not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Use recruiter-defined custom questions if present; otherwise fall back to stub
    questions = jd.get('custom_questions') or [
        {
            'type': 'mcq',
            'text': 'What is your experience with Python?',
            'options': ['Beginner', 'Intermediate', 'Advanced', 'Expert']
        },
        {
            'type': 'text',
            'text': 'Describe a challenging project you worked on.'
        },
        {
            'type': 'emotion',
            'text': 'Tell us why you are interested in this role.'
        }
    ]
    
    assessment = db.create_assessment(
        request.user['_id'],
        jd_id,
        questions
    )
    
    serializer = AssessmentSerializer(assessment)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def submit_assessment(request, assessment_id):
    """Submit assessment with emotion summaries."""
    assessment = db.get_assessment_by_id(assessment_id)
    if not assessment:
        return Response(
            {'message': 'Assessment not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    code = request.data.get('code')
    user = getattr(request, 'user', None)
    authed_candidate = isinstance(user, dict) and user.get('role') == 'candidate'

    authorized = False
    if authed_candidate and assessment.get('candidate_id') == user.get('_id'):
        authorized = True
    elif code and assessment.get('access_code') and code == assessment.get('access_code'):
        authorized = True

    if not authorized:
        return Response({'message': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
    
    # Backward/forward compatibility:
    # - frontend assessment-handler sends `emotion_summary` (overall)
    # - older flow sends `emotion_summaries` (per-question)
    raw_emotion_summaries = request.data.get('emotion_summaries', None)
    raw_emotion_summary = request.data.get('emotion_summary', None)
    opt_out_ranking = request.data.get('opt_out_ranking', False)
    answers = request.data.get('answers', None)
    time_taken = request.data.get('time_taken', None)
    proctoring_events = request.data.get('proctoring_events', None)
    proctoring_summary = request.data.get('proctoring_summary', None)
    result_status = request.data.get('result_status', None)
    result_reason = request.data.get('result_reason', None)
    result_details = request.data.get('result_details', None)

    emotion_summaries = {}
    if isinstance(raw_emotion_summaries, dict):
        emotion_summaries = raw_emotion_summaries
    elif isinstance(raw_emotion_summary, dict):
        # store overall under a single key
        emotion_summaries = {'overall': raw_emotion_summary}
    
    # Privacy check: Ensure only numeric metrics, no raw media
    # This is critical - we never store raw audio/video
    for key, value in (emotion_summaries or {}).items():
        if not isinstance(value, dict):
            return Response(
                {'message': 'Invalid emotion summary format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Verify only numeric fields
        allowed_fields = ['confidence', 'engagement', 'positivity']
        if not all(k in allowed_fields for k in value.keys()):
            return Response(
                {'message': 'Emotion summary contains invalid fields'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Compute simple overall emotion summary (average of metrics)
    overall = {'confidence': None, 'engagement': None, 'positivity': None}
    try:
        values = list(emotion_summaries.values())
        if values:
            for key in ['confidence', 'engagement', 'positivity']:
                nums = [float(v.get(key)) for v in values if v.get(key) is not None]
                if nums:
                    overall[key] = sum(nums) / len(nums)
    except Exception:
        pass

    # Persist assessment with summaries
    # Auto-grade MCQ questions if recruiter provided correct_answer
    questions = assessment.get('questions', []) or []
    grading_summary = {
        'total_questions': len(questions),
        'mcq_total': 0,
        'mcq_graded': 0,
        'mcq_correct': 0,
        'score_percent': None,
    }

    if isinstance(answers, list):
        for idx, q in enumerate(questions):
            if (q or {}).get('type') != 'mcq':
                continue
            grading_summary['mcq_total'] += 1
            correct = (q or {}).get('correct_answer', None)
            if correct is None:
                continue
            grading_summary['mcq_graded'] += 1
            cand = answers[idx] if idx < len(answers) else None
            if cand == correct:
                grading_summary['mcq_correct'] += 1

        if grading_summary['mcq_graded'] > 0:
            grading_summary['score_percent'] = round(
                (grading_summary['mcq_correct'] / grading_summary['mcq_graded']) * 100, 2
            )

    # Persist assessment with summaries + answers + grading
    db.submit_assessment(
        assessment_id,
        emotion_summaries=emotion_summaries,
        opt_out_ranking=opt_out_ranking,
        answers=answers if isinstance(answers, list) else None,
        grading_summary=grading_summary,
        time_taken=time_taken if isinstance(time_taken, int) else None,
    )

    # Persist proctoring fields (best-effort)
    try:
        extra_set = {}
        if isinstance(proctoring_events, list):
            extra_set['proctoring_events'] = proctoring_events
        if isinstance(proctoring_summary, dict):
            extra_set['proctoring_summary'] = proctoring_summary
        if isinstance(result_status, str) and result_status.strip():
            extra_set['result_status'] = result_status.strip().lower()
        if isinstance(result_reason, str) and result_reason.strip():
            extra_set['result_reason'] = result_reason.strip()
        if isinstance(result_details, dict):
            extra_set['result_details'] = result_details
        if extra_set:
            db_instance = db.get_db()
            db_instance.assessments.update_one({'_id': assessment_id}, {'$set': extra_set})
    except Exception:
        pass

    # Determine status (strict fail overrides all)
    fail_override = isinstance(result_status, str) and result_status.strip().lower() == 'failed'

    passed = False
    if grading_summary.get('score_percent') is not None:
        try:
            passed = float(grading_summary.get('score_percent')) >= 70
        except Exception:
            passed = False
    elif overall['confidence'] is not None:
        passed = overall['confidence'] >= 0.7

    if fail_override:
        status_label = 'assessment_failed'
    else:
        status_label = 'assessment_passed' if passed else 'assessment_completed'
    update_application_status(assessment['candidate_id'], assessment['jd_id'], status_label)

    # Email results summary to candidate and recruiter
    try:
        jd = db.get_jd_by_id(assessment['jd_id']) or {}
        recruiter = db.get_user_by_id(jd.get('recruiter_id')) if jd.get('recruiter_id') else None
        candidate = db.get_candidate_by_id(assessment['candidate_id']) or {}

        # Candidate email
        if candidate.get('email'):
            send_assessment_results(
                to_email=candidate['email'],
                recipient_name=candidate.get('name', 'Candidate'),
                job_title=jd.get('title', 'Position'),
                score_percent=grading_summary.get('score_percent'),
                mcq_correct=grading_summary.get('mcq_correct'),
                mcq_graded=grading_summary.get('mcq_graded'),
                time_taken=time_taken if isinstance(time_taken, int) else None,
                result_status=status_label,
                fail_reason=(result_reason if isinstance(result_reason, str) else None),
                is_recruiter=False,
            )

        # Recruiter email
        if recruiter and recruiter.get('email'):
            send_assessment_results(
                to_email=recruiter['email'],
                recipient_name=recruiter.get('name', 'Recruiter'),
                job_title=jd.get('title', 'Position'),
                score_percent=grading_summary.get('score_percent'),
                mcq_correct=grading_summary.get('mcq_correct'),
                mcq_graded=grading_summary.get('mcq_graded'),
                time_taken=time_taken if isinstance(time_taken, int) else None,
                result_status=status_label,
                fail_reason=(result_reason if isinstance(result_reason, str) else None),
                is_recruiter=True,
                candidate_name=candidate.get('name', 'Candidate'),
                candidate_email=candidate.get('email'),
            )
    except Exception as e:
        if settings.DEBUG:
            print('[DEBUG] Failed to send assessment results email: {}'.format(e))
    
    return Response({
        'message': 'Assessment submitted successfully'
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsCandidate])
def get_candidate_applications(request):
    """Get all applications for the current candidate."""
    applications = db.get_candidate_applications(request.user['_id'])
    return Response(applications)


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsCandidate])
def apply_to_jd(request):
    """Candidate applies to a JD, create assessment and email invite."""
    jd_id = request.data.get('jd_id')
    if not jd_id:
        return Response({'message': 'jd_id is required'}, status=status.HTTP_400_BAD_REQUEST)

    # Validate JD exists
    jd = db.get_jd_by_id(jd_id)
    if not jd:
        return Response({'message': 'Job description not found'}, status=status.HTTP_404_NOT_FOUND)

    candidate = request.user
    candidate_id = candidate['_id']

    # Check if candidate has already applied to this JD
    db_instance = db.get_db()
    existing_application = db_instance.applications.find_one({
        'candidate_id': candidate_id,
        'jd_id': jd_id
    })
    
    if existing_application:
        return Response(
            {'message': 'You have already applied to this job position'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Create application
    application = create_application(candidate_id, jd_id)

    # Create assessment using recruiter-defined custom questions if present
    questions = jd.get('custom_questions') or [
        {
            'type': 'mcq',
            'text': 'How many years have you worked with key skills for {}?'.format(
                jd.get('title', 'this role')
            ),
            'options': ['< 1 year', '1-3 years', '3-5 years', '5+ years']
        },
        {
            'type': 'text',
            'text': 'Describe a project where you used the main skills from this JD.'
        },
        {
            'type': 'emotion',
            'text': 'Tell us why you are a strong fit for this position.'
        }
    ]

    assessment = db.create_assessment(candidate_id, jd_id, questions)

    # Build assessment link
    host = request.get_host()
    assessment_url = f'http://{host}/assessment.html?id={assessment["_id"]}&code={assessment.get("access_code", "")}'

    # Get recruiter info for notification
    recruiter = db.get_user_by_id(jd.get('recruiter_id'))
    
    # Send HTML email to candidate (application confirmation)
    try:
        send_application_confirmation(
            candidate_email=candidate['email'],
            candidate_name=candidate.get('name', 'Candidate'),
            job_title=jd.get('title', 'Position'),
            company_name=recruiter.get('company', 'Company') if recruiter else 'Company',
            assessment_link=assessment_url
        )
    except Exception as e:
        if settings.DEBUG:
            print('[DEBUG] Failed to send candidate confirmation email: {}'.format(e))

    # Send HTML email to recruiter (new application alert)
    if recruiter and recruiter.get('email'):
        try:
            send_new_application_alert(
                recruiter_email=recruiter['email'],
                recruiter_name=recruiter.get('name', 'Recruiter'),
                candidate_name=candidate.get('name', 'Candidate'),
                candidate_email=candidate['email'],
                job_title=jd.get('title', 'Position'),
                application_date=datetime.now().strftime('%B %d, %Y')
            )
        except Exception as e:
            if settings.DEBUG:
                print('[DEBUG] Failed to send recruiter alert email: {}'.format(e))

    return Response(
        {
            'message': 'Application submitted successfully! Check your email for assessment link.',
            'application_id': application['_id'],
            'assessment_id': assessment['_id'],
            'assessment_url': assessment_url,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_all_jds(request):
    """List all available JDs for candidates to browse."""
    db_instance = db.get_db()
    jds = list(db_instance.job_descriptions.find({}))

    # If the caller is a candidate, enrich with match score + skill gaps and sort best-first
    try:
        if request.user and request.user.get('role') == 'candidate':
            candidate = db.get_candidate_by_id(request.user['_id']) or {}
            for jd in jds:
                try:
                    jd['match_score'] = db.calculate_match_score_stub(candidate, jd)
                except Exception:
                    jd['match_score'] = None
                try:
                    jd['skill_gaps'] = db.calculate_skill_gaps(candidate, jd)
                except Exception:
                    jd['skill_gaps'] = []

            jds.sort(key=lambda x: (x.get('match_score') is not None, x.get('match_score') or 0), reverse=True)
    except Exception:
        pass

    serializer = JobDescriptionSerializer(jds, many=True)
    return Response(serializer.data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_jds(request):
    """List or create JDs."""
    if request.method == 'GET':
        jds = db.get_jds_by_recruiter(request.user['_id'])
        serializer = JobDescriptionSerializer(jds, many=True)
        return Response(serializer.data)
    
    elif request.method == 'POST':
        serializer = JobDescriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        jd = db.create_jd(
            data['title'],
            data['description'],
            data['required_skills'],
            request.user['_id'],
            data.get('custom_questions', [])
        )
        
        serializer = JobDescriptionSerializer(jd)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_jd_detail(request, jd_id):
    """Get, update, or delete a JD."""
    jd = db.get_jd_by_id(jd_id)
    if not jd:
        return Response(
            {'message': 'JD not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if jd['recruiter_id'] != request.user['_id']:
        return Response(
            {'message': 'Unauthorized'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if request.method == 'GET':
        serializer = JobDescriptionSerializer(jd)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = JobDescriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        db.update_jd(
            jd_id,
            data['title'],
            data['description'],
            data['required_skills']
        )
        
        updated_jd = db.get_jd_by_id(jd_id)
        serializer = JobDescriptionSerializer(updated_jd)
        return Response(serializer.data)
    
    elif request.method == 'DELETE':
        # Delete JD (stub - would also clean up related data)
        from api.db import get_db
        db_instance = get_db()
        db_instance.job_descriptions.delete_one({'_id': jd_id})
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_candidates(request):
    """Get candidates with filters and latest application status."""
    jd_id = request.query_params.get('jd')
    sort = request.query_params.get('sort', 'match')
    skill = request.query_params.get('skill')
    
    if jd_id:
        candidates = db.get_candidates_for_jd(jd_id, sort)
    else:
        # Get all candidates (stub - would filter by skill)
        from api.db import get_db
        db_instance = get_db()
        candidates = list(db_instance.candidates.find({}))
        for candidate in candidates:
            candidate.pop('password_hash', None)

    # Enrich with latest application status for optional cleared view
    from api.db import get_db
    db_instance = get_db()
    for c in candidates:
        apps_query = {'candidate_id': c['_id']}
        if jd_id:
            apps_query['jd_id'] = jd_id
        apps = list(
            db_instance.applications.find(apps_query).sort('applied_at', -1).limit(1)
        )
        if apps:
            c['latest_application_status'] = apps[0].get('status')
    
    # Filter by skill if provided
    if skill:
        candidates = [c for c in candidates if skill.lower() in [s.lower() for s in c.get('skills', [])]]
    
    serializer = CandidateSerializer(candidates, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_candidate_detail(request, candidate_id):
    """Get detailed candidate information."""
    candidate = db.get_candidate_by_id(candidate_id)
    if not candidate:
        return Response(
            {'message': 'Candidate not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Get assessments
    assessments = []
    for assessment_id in candidate.get('assessments', []):
        assessment = db.get_assessment_by_id(assessment_id)
        if assessment:
            jd = db.get_jd_by_id(assessment['jd_id'])
            if jd:
                assessment['jd_title'] = jd.get('title')
            assessments.append(assessment)
    
    candidate['assessments'] = assessments
    
    # Calculate match score if JD provided
    jd_id = request.query_params.get('jd')
    if jd_id:
        jd = db.get_jd_by_id(jd_id)
        if jd:
            candidate['match_score'] = db.calculate_match_score_stub(candidate, jd)
    
    serializer = CandidateSerializer(candidate)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_get_assessment(request, assessment_id):
    """Recruiter can fetch an assessment only if it belongs to one of their JDs."""
    assessment = db.get_assessment_by_id(assessment_id)
    if not assessment:
        return Response({'message': 'Assessment not found'}, status=status.HTTP_404_NOT_FOUND)

    jd = db.get_jd_by_id(assessment.get('jd_id'))
    if not jd or jd.get('recruiter_id') != request.user['_id']:
        return Response({'message': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)

    serializer = AssessmentSerializer(assessment)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_results(request):
    """Recruiter results: list assessment outcomes for this recruiter's JDs."""
    recruiter_id = request.user['_id']
    jd_id = request.query_params.get('jd')
    min_score = request.query_params.get('min_score')
    max_score = request.query_params.get('max_score')
    flagged = request.query_params.get('flagged')
    submitted = request.query_params.get('submitted')

    try:
        min_score = float(min_score) if min_score not in (None, '') else None
    except Exception:
        min_score = None
    try:
        max_score = float(max_score) if max_score not in (None, '') else None
    except Exception:
        max_score = None

    flagged_bool = None
    if isinstance(flagged, str) and flagged.strip() != '':
        flagged_bool = flagged.lower() in ('1', 'true', 'yes')

    submitted_bool = None
    if isinstance(submitted, str) and submitted.strip() != '':
        submitted_bool = submitted.lower() in ('1', 'true', 'yes')

    db_instance = db.get_db()
    recruiter_jds = list(db_instance.job_descriptions.find({'recruiter_id': recruiter_id}))
    jd_map = {j['_id']: j for j in recruiter_jds}

    jd_ids = list(jd_map.keys())
    if jd_id:
        if jd_id not in jd_map:
            return Response({'message': 'Unauthorized JD'}, status=status.HTTP_403_FORBIDDEN)
        jd_ids = [jd_id]

    query = {'jd_id': {'$in': jd_ids}}
    if submitted_bool is not None:
        query['submitted'] = submitted_bool

    assessments = list(db_instance.assessments.find(query))

    results = []
    for a in assessments:
        cand = db.get_candidate_by_id(a.get('candidate_id')) or {}
        jd_doc = jd_map.get(a.get('jd_id')) or {}

        gs = a.get('grading_summary') or {}
        score = gs.get('score_percent')
        try:
            score_num = float(score) if score is not None else None
        except Exception:
            score_num = None

        proctor = a.get('proctoring_summary') or {}
        is_flagged = (
            (proctor.get('multi_face_count', 0) or 0) > 0
            or (proctor.get('tab_switch_count', 0) or 0) > 0
            or (proctor.get('no_face_total_seconds', 0) or 0) >= 15
        )

        if min_score is not None and (score_num is None or score_num < min_score):
            continue
        if max_score is not None and (score_num is None or score_num > max_score):
            continue
        if flagged_bool is not None and is_flagged != flagged_bool:
            continue

        results.append({
            'assessment_id': a.get('_id'),
            'jd_id': a.get('jd_id'),
            'jd_title': jd_doc.get('title'),
            'candidate_id': a.get('candidate_id'),
            'candidate_name': cand.get('name'),
            'candidate_email': cand.get('email'),
            'submitted': bool(a.get('submitted')),
            'time_taken': a.get('time_taken'),
            'score_percent': score_num,
            'mcq_correct': gs.get('mcq_correct'),
            'mcq_graded': gs.get('mcq_graded'),
            'emotion_summaries': a.get('emotion_summaries') or {},
            'proctoring_summary': proctor,
            'flagged': is_flagged,
            'timestamp': a.get('timestamp'),
        })

    results.sort(key=lambda r: (r.get('submitted', False), r.get('score_percent') or 0), reverse=True)
    return Response(results, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_results_export(request):
    """Export recruiter results as CSV."""
    # Reuse JSON endpoint logic
    resp = recruiter_results(request)
    if resp.status_code != 200:
        return resp

    rows = resp.data if isinstance(resp.data, list) else []

    out = HttpResponse(content_type='text/csv')
    out['Content-Disposition'] = 'attachment; filename="results.csv"'

    writer = csv.writer(out)
    writer.writerow([
        'assessment_id', 'jd_title', 'candidate_name', 'candidate_email', 'submitted',
        'score_percent', 'mcq_correct', 'mcq_graded', 'time_taken',
        'flagged', 'no_face_total_seconds', 'tab_switch_count', 'multi_face_count',
        'timestamp'
    ])

    for r in rows:
        p = r.get('proctoring_summary') or {}
        writer.writerow([
            r.get('assessment_id'),
            r.get('jd_title'),
            r.get('candidate_name'),
            r.get('candidate_email'),
            r.get('submitted'),
            r.get('score_percent'),
            r.get('mcq_correct'),
            r.get('mcq_graded'),
            r.get('time_taken'),
            r.get('flagged'),
            p.get('no_face_total_seconds'),
            p.get('tab_switch_count'),
            p.get('multi_face_count'),
            r.get('timestamp'),
        ])

    return out


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsRecruiter])
def recruiter_run_automation(request):
    """Run automation: reminder emails for incomplete assessments + pipeline stage transitions."""
    recruiter_id = request.user['_id']
    db_instance = db.get_db()

    recruiter_jds = list(db_instance.job_descriptions.find({'recruiter_id': recruiter_id}))
    jd_map = {j['_id']: j for j in recruiter_jds}
    jd_ids = list(jd_map.keys())

    now = datetime.utcnow()
    reminders_sent = 0
    pipeline_updates = 0

    # Reminder emails for not-submitted assessments
    pending = list(db_instance.assessments.find({'jd_id': {'$in': jd_ids}, 'submitted': False}))
    for a in pending:
        ts = a.get('timestamp')
        try:
            created = datetime.fromisoformat(ts) if isinstance(ts, str) else None
        except Exception:
            created = None
        if not created:
            continue

        age_s = int((now - created).total_seconds())
        # 1 hour and 24 hours reminders
        flags = a.get('automation_flags') or {}
        candidate = db.get_candidate_by_id(a.get('candidate_id')) or {}
        jd_doc = jd_map.get(a.get('jd_id')) or {}

        host = request.get_host()
        link = f'http://{host}/assessment.html?id={a.get("_id")}'

        if age_s >= 3600 and not flags.get('reminder_1h'):
            try:
                if candidate.get('email'):
                    send_assessment_invitation(candidate['email'], duration='Reminder', assessment_link=link)
                flags['reminder_1h'] = True
                db_instance.assessments.update_one({'_id': a['_id']}, {'$set': {'automation_flags': flags}})
                reminders_sent += 1
            except Exception:
                pass

        if age_s >= 86400 and not flags.get('reminder_24h'):
            try:
                if candidate.get('email'):
                    send_assessment_invitation(candidate['email'], duration='Final Reminder', assessment_link=link)
                flags['reminder_24h'] = True
                db_instance.assessments.update_one({'_id': a['_id']}, {'$set': {'automation_flags': flags}})
                reminders_sent += 1
            except Exception:
                pass

    # Pipeline stage transitions based on score + proctoring flags
    completed = list(db_instance.assessments.find({'jd_id': {'$in': jd_ids}, 'submitted': True}))
    for a in completed:
        flags = a.get('automation_flags') or {}
        if flags.get('pipeline_updated'):
            continue

        gs = a.get('grading_summary') or {}
        score = gs.get('score_percent')
        try:
            score_num = float(score) if score is not None else None
        except Exception:
            score_num = None

        proctor = a.get('proctoring_summary') or {}
        is_flagged = (
            (proctor.get('multi_face_count', 0) or 0) > 0
            or (proctor.get('tab_switch_count', 0) or 0) > 0
            or (proctor.get('no_face_total_seconds', 0) or 0) >= 60
        )

        # Simple rule: pass if >= 70 and not flagged; else completed
        status_label = 'assessment_completed'
        if score_num is not None and score_num >= 70 and not is_flagged:
            status_label = 'assessment_passed'

        try:
            update_application_status(a.get('candidate_id'), a.get('jd_id'), status_label)
            flags['pipeline_updated'] = True
            flags['pipeline_status'] = status_label
            db_instance.assessments.update_one({'_id': a['_id']}, {'$set': {'automation_flags': flags}})
            pipeline_updates += 1
        except Exception:
            pass

    return Response({
        'message': 'Automation run completed',
        'reminders_sent': reminders_sent,
        'pipeline_updates': pipeline_updates,
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ml_score_match(request):
    """ML endpoint for match scoring."""
    candidate_id = request.data.get('candidate_id')
    jd_id = request.data.get('jd_id')
    
    if not candidate_id or not jd_id:
        return Response(
            {'message': 'candidate_id and jd_id are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    candidate = db.get_candidate_by_id(candidate_id)
    jd = db.get_jd_by_id(jd_id)
    
    if not candidate or not jd:
        return Response(
            {'message': 'Candidate or JD not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Score match using ML service
    match_score, reasons = score_match(candidate, jd)
    
    serializer = MatchScoreSerializer({
        'match_score': match_score,
        'reasons': reasons
    })
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ml_score_emotion(request):
    """ML endpoint for emotion scoring."""
    # This endpoint would process emotion data if server-side processing is used
    # For privacy-first design, prefer client-side processing
    
    emotion_data = request.data.get('emotion_data')
    if not emotion_data:
        return Response(
            {'message': 'emotion_data is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Privacy check: Ensure no raw media
    # In production, this would extract features and delete raw data immediately
    # For now, return stub metrics
    
    metrics = score_emotion(emotion_data)
    
    serializer = EmotionScoreSerializer(metrics)
    return Response(serializer.data)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def password_reset_request(request):
    """Request password reset - sends email with reset link."""
    email = request.data.get('email')
    if not email:
        return Response(
            {'message': 'Email is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = db.get_user_by_email(email)
    if not user:
        # Don't reveal if email exists for security
        return Response(
            {'message': 'If the email exists, a reset link has been sent'},
            status=status.HTTP_200_OK
        )
    
    # Generate reset token (OTP-based for simplicity)
    reset_token = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    db.create_otp(email, reset_token)  # Reuse OTP table for reset tokens
    
    # Send password reset email
    try:
        reset_link = f"http://127.0.0.1:8000/reset-password.html?token={reset_token}&email={email}"
        support_link = "http://127.0.0.1:8000/support.html"
        send_password_reset(email, reset_link, support_link)
    except Exception as e:
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send password reset email: {e}")
    
    return Response(
        {'message': 'If the email exists, a reset link has been sent'},
        status=status.HTTP_200_OK
    )


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def password_reset_confirm(request):
    """Confirm password reset with token."""
    email = request.data.get('email')
    token = request.data.get('token')
    new_password = request.data.get('new_password')
    
    if not all([email, token, new_password]):
        return Response(
            {'message': 'Email, token, and new password are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Verify token
    otp_record = db.get_otp(email)
    if not otp_record or otp_record.get('otp') != token:
        return Response(
            {'message': 'Invalid or expired reset token'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Update password
    user = db.get_user_by_email(email)
    if not user:
        return Response(
            {'message': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db.update_user_password(user['_id'], password_hash)
    
    # Delete used token
    db.delete_otp(email)
    
    return Response(
        {'message': 'Password reset successful'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsRecruiter])
def schedule_interview(request):
    """Schedule interview and send invitation email to candidate."""
    candidate_id = request.data.get('candidate_id')
    job_role = request.data.get('job_role')
    date_time = request.data.get('date_time')
    mode = request.data.get('mode', 'Online')
    
    if not all([candidate_id, job_role, date_time]):
        return Response(
            {'message': 'candidate_id, job_role, and date_time are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    candidate = db.get_user_by_id(candidate_id)
    if not candidate:
        return Response(
            {'message': 'Candidate not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Send interview invitation email
    try:
        confirm_link = f"http://127.0.0.1:8000/candidate-dashboard.html?interview=confirm"
        send_interview_invitation(
            candidate['email'],
            candidate['name'],
            job_role,
            date_time,
            mode,
            confirm_link
        )
    except Exception as e:
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send interview invitation: {e}")
        return Response(
            {'message': 'Failed to send interview invitation'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    return Response(
        {'message': 'Interview invitation sent successfully'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsRecruiter])
def update_application_status_endpoint(request):
    """Update application status and notify candidate via email."""
    candidate_id = request.data.get('candidate_id')
    jd_id = request.data.get('jd_id')
    new_status = request.data.get('status')
    
    if not all([candidate_id, jd_id, new_status]):
        return Response(
            {'message': 'candidate_id, jd_id, and status are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    candidate = db.get_user_by_id(candidate_id)
    jd = db.get_jd_by_id(jd_id)
    
    if not candidate or not jd:
        return Response(
            {'message': 'Candidate or JD not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Update application status
    update_application_status(candidate_id, jd_id, new_status)
    
    # Send status update email
    try:
        dashboard_link = "http://127.0.0.1:8000/candidate-dashboard.html"
        send_application_status_update(
            candidate['email'],
            candidate['name'],
            jd['title'],
            new_status,
            dashboard_link
        )
    except Exception as e:
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send status update email: {e}")
    
    return Response(
        {'message': 'Application status updated and candidate notified'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsRecruiter])
def send_offer(request):
    """Send offer letter email to candidate."""
    candidate_id = request.data.get('candidate_id')
    job_role = request.data.get('job_role')
    company_name = request.data.get('company_name')
    
    if not all([candidate_id, job_role, company_name]):
        return Response(
            {'message': 'candidate_id, job_role, and company_name are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    candidate = db.get_user_by_id(candidate_id)
    if not candidate:
        return Response(
            {'message': 'Candidate not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Send offer letter email
    try:
        accept_link = f"http://127.0.0.1:8000/candidate-dashboard.html?offer=accept&candidate_id={candidate_id}"
        send_offer_letter(
            candidate['email'],
            job_role,
            company_name,
            accept_link
        )
    except Exception as e:
        if settings.DEBUG:
            print(f"[DEBUG] Failed to send offer letter: {e}")
        return Response(
            {'message': 'Failed to send offer letter'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    return Response(
        {'message': 'Offer letter sent successfully'},
        status=status.HTTP_200_OK
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_user_data(request):
    """Delete user data (GDPR compliance)."""
    user_id = request.user['_id']
    
    # Only allow candidates to delete their own data (or admin)
    if request.user['role'] == 'candidate':
        db.delete_candidate_data(user_id)
        return Response({
            'message': 'Data deleted successfully'
        }, status=status.HTTP_200_OK)
    
    return Response(
        {'message': 'Unauthorized'},
        status=status.HTTP_403_FORBIDDEN
    )

