"""
API URL routing.
"""
from django.urls import path
from api import views

urlpatterns = [
    # Authentication
    path('auth/signup', views.signup, name='signup'),
    path('auth/verify-otp', views.verify_otp, name='verify-otp'),
    path('auth/login', views.login_view, name='login'),
    path('auth/password-reset-request', views.password_reset_request, name='password-reset-request'),
    path('auth/password-reset-confirm', views.password_reset_confirm, name='password-reset-confirm'),
    
    # Resume
    path('resumes/upload', views.upload_resume, name='upload-resume'),
    path('resumes/me', views.get_my_resume, name='my-resume'),
    path('resumes/delete', views.delete_my_resume, name='delete-my-resume'),
    # Assessments
    path('assessments/start', views.start_assessment, name='start-assessment'),
    path('assessments/<str:assessment_id>', views.get_assessment, name='get-assessment'),
    path('assessments/<str:assessment_id>/submit', views.submit_assessment, name='submit-assessment'),
    
    # Candidate endpoints
    path('candidates/applications', views.get_candidate_applications, name='candidate-applications'),
    path('candidates/apply', views.apply_to_jd, name='candidate-apply'),
    path('candidates/jds', views.list_all_jds, name='list-all-jds'),
    
    # Recruiter endpoints
    path('recruiter/jds', views.recruiter_jds, name='recruiter-jds'),
    path('recruiter/jds/<str:jd_id>', views.recruiter_jd_detail, name='recruiter-jd-detail'),
    path('recruiter/candidates', views.recruiter_candidates, name='recruiter-candidates'),
    path('recruiter/candidates/<str:candidate_id>', views.recruiter_candidate_detail, name='recruiter-candidate-detail'),
    path('recruiter/assessments/<str:assessment_id>', views.recruiter_get_assessment, name='recruiter-get-assessment'),
    path('recruiter/results', views.recruiter_results, name='recruiter-results'),
    path('recruiter/results/export', views.recruiter_results_export, name='recruiter-results-export'),
    path('recruiter/automation/run', views.recruiter_run_automation, name='recruiter-run-automation'),
    path('recruiter/schedule-interview', views.schedule_interview, name='schedule-interview'),
    path('recruiter/update-application-status', views.update_application_status_endpoint, name='update-application-status'),
    path('recruiter/send-offer', views.send_offer, name='send-offer'),
    
    # ML endpoints
    path('ml/score/match', views.ml_score_match, name='ml-score-match'),
    path('ml/score/emotion', views.ml_score_emotion, name='ml-score-emotion'),
    
    # Privacy
    path('user/delete-data', views.delete_user_data, name='delete-user-data'),
]

