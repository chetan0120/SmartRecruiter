"""
JWT Authentication for DRF.
"""
import jwt
from rest_framework import authentication, exceptions
from django.conf import settings
from api.db import get_user_by_id


class DictUser:
    """Lightweight wrapper to adapt a dict user to DRF expectations."""
    def __init__(self, data: dict):
        self._data = data or {}
    
    # DRF checks this attribute/property
    @property
    def is_authenticated(self):  # noqa: D401
        return True
    
    # Preserve existing usage like request.user.get('role')
    def get(self, key, default=None):
        return self._data.get(key, default)
    
    # Allow dict-like access if ever needed
    def __getitem__(self, key):
        return self._data[key]
    
    def __contains__(self, key):
        return key in self._data
    
    def __repr__(self):
        return f"DictUser({self._data!r})"


class JWTAuthentication(authentication.BaseAuthentication):
    """JWT token authentication."""
    
    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return None
        
        token = auth_header.split(' ')[1]
        
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            user_id = payload.get('user_id')
            user = get_user_by_id(user_id)
            
            if not user:
                raise exceptions.AuthenticationFailed('User not found')
            
            # Wrap raw dict so DRF's IsAuthenticated and our custom permissions both work
            return (DictUser(user), token)
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token expired')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token')

