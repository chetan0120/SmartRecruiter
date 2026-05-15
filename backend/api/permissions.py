"""
Custom permissions for role-based access control.
"""
from rest_framework import permissions


class IsRecruiter(permissions.BasePermission):
    """Permission check for recruiter role."""
    
    def has_permission(self, request, view):
        if not request.user:
            return False
        return request.user.get('role') == 'recruiter'


class IsCandidate(permissions.BasePermission):
    """Permission check for candidate role."""
    
    def has_permission(self, request, view):
        if not request.user:
            return False
        return request.user.get('role') == 'candidate'


class IsAdmin(permissions.BasePermission):
    """Permission check for admin role."""
    
    def has_permission(self, request, view):
        if not request.user:
            return False
        return request.user.get('role') == 'admin'

