"""Email notification service for Smart Recruit."""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

BRAND = {
    'brand_name': 'Smart Recruit',
    'brand_color': '#0b5ed7',
    'website_link': 'https://smartrecruit.example.com',
}


def _send_email(template_name: str, subject: str, to_email: str, context: dict):
    """Internal helper to send HTML email."""
    ctx = {**BRAND, **(context or {})}
    html_content = render_to_string(f'email_services/{template_name}.html', ctx)
    text_content = strip_tags(html_content)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', None),
        to=[to_email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send(fail_silently=False)


def send_otp_verification(to_email: str, otp: str, *, minutes_valid: int = 5):
    """Send OTP verification email."""
    subject = "Your Smart Recruit OTP Code"
    context = {'otp': otp, 'minutes_valid': minutes_valid}
    _send_email('otp_verification', subject, to_email, context)


def send_account_created(to_email: str, user_name: str, dashboard_link: str):
    """Send account created welcome email."""
    subject = "Welcome to Smart Recruit"
    context = {'user_name': user_name, 'dashboard_link': dashboard_link}
    _send_email('account_created', subject, to_email, context)


def send_password_reset(to_email: str, reset_link: str, support_link: str = '#'):
    """Send password reset email."""
    subject = "Reset Your Smart Recruit Password"
    context = {'reset_link': reset_link, 'support_link': support_link}
    _send_email('password_reset', subject, to_email, context)


def send_interview_invitation(to_email: str, candidate_name: str, job_role: str, date_time: str, mode: str, confirm_link: str):
    """Send interview invitation email."""
    subject = f"Interview Invitation - {job_role}"
    context = {
        'candidate_name': candidate_name,
        'job_role': job_role,
        'date_time': date_time,
        'mode': mode,
        'confirm_link': confirm_link,
    }
    _send_email('interview_invitation', subject, to_email, context)


def send_assessment_invitation(to_email: str, duration: str, assessment_link: str):
    """Send assessment invitation email."""
    subject = "Assessment Invitation"
    context = {'duration': duration, 'assessment_link': assessment_link}
    _send_email('assessment_invitation', subject, to_email, context)


def send_application_status_update(to_email: str, candidate_name: str, job_role: str, status: str, dashboard_link: str):
    """Send application status update email."""
    subject = f"Application Update - {job_role}: {status}"
    context = {
        'candidate_name': candidate_name,
        'job_role': job_role,
        'status': status,
        'dashboard_link': dashboard_link,
    }
    _send_email('application_status_update', subject, to_email, context)


def send_offer_letter(to_email: str, candidate_name: str, job_title: str, company_name: str, offer_details: str):
    """Send offer letter email."""
    subject = f"Job Offer from {company_name}"
    context = {
        'candidate_name': candidate_name,
        'job_title': job_title,
        'company_name': company_name,
        'offer_details': offer_details,
    }
    _send_email('offer_letter', subject, to_email, context)


def send_application_confirmation(candidate_email: str, candidate_name: str, job_title: str, company_name: str, assessment_link: str):
    """Send application confirmation email to candidate."""
    subject = f"Application Received - {job_title} at {company_name}"
    context = {
        'candidate_name': candidate_name,
        'job_title': job_title,
        'company_name': company_name,
        'assessment_link': assessment_link,
    }
    _send_email('application_confirmation', subject, candidate_email, context)


def send_new_application_alert(recruiter_email: str, recruiter_name: str, candidate_name: str, candidate_email: str, job_title: str, application_date: str):
    """Send new application alert email to recruiter."""
    subject = f"New Application for {job_title}"
    context = {
        'recruiter_name': recruiter_name,
        'candidate_name': candidate_name,
        'candidate_email': candidate_email,
        'job_title': job_title,
        'application_date': application_date,
    }
    _send_email('new_application_alert', subject, recruiter_email, context)


def send_assessment_results(
    *,
    to_email: str,
    recipient_name: str,
    job_title: str,
    score_percent=None,
    mcq_correct=None,
    mcq_graded=None,
    time_taken=None,
    result_status: str = None,
    fail_reason: str = None,
    is_recruiter: bool = False,
    candidate_name: str = None,
    candidate_email: str = None,
):
    """Send assessment result summary email."""
    if is_recruiter:
        subject = f"Assessment Completed - {job_title}"
    else:
        subject = f"Your Assessment Results - {job_title}"

    context = {
        'recipient_name': recipient_name,
        'job_title': job_title,
        'score_percent': score_percent,
        'mcq_correct': mcq_correct,
        'mcq_graded': mcq_graded,
        'time_taken': time_taken,
        'result_status': result_status,
        'fail_reason': fail_reason,
        'is_recruiter': is_recruiter,
        'candidate_name': candidate_name,
        'candidate_email': candidate_email,
    }
    _send_email('assessment_results', subject, to_email, context)


def send_recruiter_welcome(to_email: str, recruiter_name: str, post_job_link: str):
    """Send recruiter welcome email."""
    subject = "Welcome to Smart Recruit (Recruiter)"
    context = {'recruiter_name': recruiter_name, 'post_job_link': post_job_link}
    _send_email('recruiter_welcome', subject, to_email, context)