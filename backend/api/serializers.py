"""
DRF Serializers for API responses.
"""
from rest_framework import serializers


class CandidateSerializer(serializers.Serializer):
    """Serializer for Candidate documents."""
    _id = serializers.CharField(read_only=True)
    name = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.CharField(read_only=True)
    skills = serializers.ListField(child=serializers.CharField(), required=False)
    resume_parsed = serializers.DictField(required=False, allow_null=True)
    assessments = serializers.ListField(required=False)
    emotion_summary = serializers.DictField(required=False)
    applications = serializers.ListField(required=False)
    match_score = serializers.FloatField(required=False, allow_null=True)


class RecruiterSerializer(serializers.Serializer):
    """Serializer for Recruiter documents."""
    _id = serializers.CharField(read_only=True)
    name = serializers.CharField()
    email = serializers.EmailField()
    company = serializers.CharField()
    role = serializers.CharField(read_only=True)
    posted_jds = serializers.ListField(required=False)


class RequiredSkillSerializer(serializers.Serializer):
    """Serializer for required skills with weights."""
    skill = serializers.CharField()
    weight = serializers.FloatField(min_value=0.0, max_value=1.0)


class AssessmentQuestionSerializer(serializers.Serializer):
    """Serializer for custom assessment questions."""
    type = serializers.ChoiceField(choices=['mcq', 'text', 'coding'])
    text = serializers.CharField()
    options = serializers.ListField(child=serializers.CharField(), required=False)
    correct_answer = serializers.CharField(required=False, allow_null=True)
    time_limit = serializers.IntegerField(required=False, default=300)  # seconds


class JobDescriptionSerializer(serializers.Serializer):
    """Serializer for Job Description documents."""
    _id = serializers.CharField(read_only=True)
    title = serializers.CharField()
    description = serializers.CharField()
    required_skills = RequiredSkillSerializer(many=True)
    custom_questions = AssessmentQuestionSerializer(many=True, required=False)
    recruiter_id = serializers.CharField(read_only=True)
    applicants = serializers.ListField(required=False)


class AssessmentSerializer(serializers.Serializer):
    """Serializer for Assessment documents."""
    _id = serializers.CharField(read_only=True)
    access_code = serializers.CharField(required=False)
    candidate_id = serializers.CharField()
    jd_id = serializers.CharField()
    questions = serializers.ListField(
        child=serializers.DictField()
    )
    answers = serializers.ListField(required=False)
    grading_summary = serializers.DictField(required=False)
    time_taken = serializers.IntegerField(required=False)
    proctoring_events = serializers.ListField(required=False)
    proctoring_summary = serializers.DictField(required=False)
    result_status = serializers.CharField(required=False)
    result_reason = serializers.CharField(required=False)
    skill_scores = serializers.DictField(required=False)
    emotion_summaries = serializers.DictField(required=False)  # Only numeric metrics
    timestamp = serializers.DateTimeField(read_only=True)
    submitted = serializers.BooleanField(read_only=True)
    opt_out_ranking = serializers.BooleanField(required=False)


class SignupSerializer(serializers.Serializer):
    """Serializer for signup."""
    name = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=['candidate', 'recruiter'])
    company = serializers.CharField(required=False)  # Required for recruiter


class OTPVerifySerializer(serializers.Serializer):
    """Serializer for OTP verification."""
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6, min_length=6)


class LoginSerializer(serializers.Serializer):
    """Serializer for login."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)


class ResumeUploadSerializer(serializers.Serializer):
    """Serializer for resume upload response."""
    skills = serializers.ListField(child=serializers.CharField())
    experience = serializers.ListField(required=False)
    education = serializers.ListField(required=False)
    parsed_data = serializers.DictField(required=False)


class MatchScoreSerializer(serializers.Serializer):
    """Serializer for match score response."""
    match_score = serializers.FloatField()
    reasons = serializers.ListField(child=serializers.CharField())


class EmotionScoreSerializer(serializers.Serializer):
    """Serializer for emotion score response."""
    confidence = serializers.FloatField()
    engagement = serializers.FloatField()
    positivity = serializers.FloatField()

