"""
URL configuration for SmartRecruit project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponseRedirect, FileResponse, HttpResponseNotFound, HttpResponse
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions
import os

schema_view = get_schema_view(
   openapi.Info(
      title="SmartRecruit API",
      default_version='v1',
      description="API documentation for Smart Recruitment Platform",
      terms_of_service="https://www.example.com/terms/",
      contact=openapi.Contact(email="contact@smartrecruit.local"),
      license=openapi.License(name="BSD License"),
   ),
   public=True,
   permission_classes=(permissions.AllowAny,),
)

# Frontend file serving function
def serve_frontend_file(request, filename):
    """Serve frontend HTML files"""
    try:
        frontend_dir = getattr(settings, 'FRONTEND_DIR', None)
        if not frontend_dir:
            return HttpResponse('FRONTEND_DIR not configured in settings', status=500)
        
        file_path = os.path.join(frontend_dir, filename)
        if not os.path.exists(file_path):
            # Try to serve index.html as fallback
            index_path = os.path.join(frontend_dir, 'index.html')
            if os.path.exists(index_path):
                file_path = index_path
            else:
                return HttpResponse(f'File not found: {filename}. Checked: {file_path}', status=404)
        
        with open(file_path, 'rb') as f:
            content = f.read()
            response = HttpResponse(content, content_type='text/html; charset=utf-8')
            return response
    except Exception as e:
        import traceback
        error_msg = f'Error serving frontend file: {str(e)}\n{traceback.format_exc()}'
        return HttpResponse(error_msg, status=500)

# Serve CSS and JS files
def serve_root_static(request, filename):
    """Serve CSS/JS files from root"""
    try:
        frontend_dir = getattr(settings, 'FRONTEND_DIR', None)
        if not frontend_dir:
            # Fallback: resolve relative to this Django project (helps when settings misconfigured)
            try:
                frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend'))
            except Exception:
                frontend_dir = None
        if not frontend_dir:
            return HttpResponse('FRONTEND_DIR not configured', status=500)
        
        file_path = os.path.join(frontend_dir, filename)
        if not os.path.exists(file_path):
            return HttpResponseNotFound(f'File not found: {filename}')
        
        # Determine content type
        if filename.endswith('.css'):
            content_type = 'text/css'
        elif filename.endswith('.js'):
            content_type = 'application/javascript'
        else:
            content_type = 'application/octet-stream'
        
        with open(file_path, 'rb') as f:
            content = f.read()
            response = HttpResponse(content, content_type=content_type)
            return response
    except Exception as e:
        import traceback
        error_msg = f'Error serving static file: {str(e)}\n{traceback.format_exc()}'
        return HttpResponse(error_msg, status=500)

urlpatterns = [
    # Frontend pages - must be before API to catch root requests
    path('', serve_frontend_file, {'filename': 'index.html'}, name='home'),
    path('index.html', serve_frontend_file, {'filename': 'index.html'}, name='index'),
    path('signup.html', serve_frontend_file, {'filename': 'signup.html'}, name='signup'),
    path('login.html', serve_frontend_file, {'filename': 'login.html'}, name='login'),
    path('reset-password.html', serve_frontend_file, {'filename': 'reset-password.html'}, name='reset-password'),
    path('support.html', serve_frontend_file, {'filename': 'support.html'}, name='support'),
    path('candidate-dashboard.html', serve_frontend_file, {'filename': 'candidate-dashboard.html'}, name='candidate-dashboard'),
    path('recruiter-dashboard.html', serve_frontend_file, {'filename': 'recruiter-dashboard.html'}, name='recruiter-dashboard'),
    path('assessment.html', serve_frontend_file, {'filename': 'assessment.html'}, name='assessment'),
    path('candidate-report.html', serve_frontend_file, {'filename': 'candidate-report.html'}, name='candidate-report'),
    
    # Frontend static files
    path('styles.css', serve_root_static, {'filename': 'styles.css'}, name='styles'),
    path('scripts.js', serve_root_static, {'filename': 'scripts.js'}, name='scripts'),
    path('assessment-handler.js', serve_root_static, {'filename': 'assessment-handler.js'}, name='assessment-handler'),
    
    # API and admin
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Serve static files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
