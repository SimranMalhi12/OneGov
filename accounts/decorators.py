from functools import wraps
from django.conf import settings
from django.shortcuts import redirect
from django.contrib import messages


def is_superadmin_user(user):
    if not user or not user.is_authenticated:
        return False
    profile = getattr(user, 'citizen_profile', None)
    return user.username == settings.SUPERADMIN_USERNAME or (
        profile is not None and profile.role == 'SUPERADMIN'
    )


def is_verified_admin_user(user):
    if not user or not user.is_authenticated:
        return False
    if is_superadmin_user(user) or user.is_superuser:
        return True
    profile = getattr(user, 'citizen_profile', None)
    if profile and profile.role == 'ADMIN':
        admin_profile = getattr(user, 'admin_profile', None)
        if admin_profile is not None:
            return admin_profile.verification_status == 'VERIFIED'
        return True
    return user.is_staff


def citizen_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this citizen portal service.")
            return redirect('login')
        if is_superadmin_user(request.user):
            return redirect('superadmin_dashboard')
        profile = getattr(request.user, 'citizen_profile', None)
        if profile and profile.role == 'ADMIN' and not request.user.is_superuser:
            return redirect('admin_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in with administrator credentials.")
            return redirect('admin_login')
        admin_profile = getattr(request.user, 'admin_profile', None)
        if admin_profile is not None and admin_profile.verification_status != 'VERIFIED' and not is_superadmin_user(request.user):
            messages.warning(request, "Your Administration account is pending SuperAdmin verification.")
            return redirect('admin_login')
        if not is_verified_admin_user(request.user):
            messages.error(request, "Access denied. Verified Administrator privileges required.")
            return redirect('citizen_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def superadmin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please sign in using SuperAdmin credentials.")
            return redirect('superadmin_login')
        if not is_superadmin_user(request.user):
            messages.error(request, "Access denied. SuperAdmin authority privileges required.")
            return redirect('dashboard_router')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
