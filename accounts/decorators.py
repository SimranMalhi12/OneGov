from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def citizen_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this citizen portal service.")
            return redirect('login')
        profile = getattr(request.user, 'citizen_profile', None)
        if profile and profile.role == 'ADMIN' and not request.user.is_superuser:
            # If strictly admin account, redirect to admin dashboard
            return redirect('admin_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in with administrator credentials.")
            return redirect('login')
        profile = getattr(request.user, 'citizen_profile', None)
        is_admin = (profile and profile.role == 'ADMIN') or request.user.is_staff or request.user.is_superuser
        if not is_admin:
            messages.error(request, "Access denied. Administrator privileges required.")
            return redirect('citizen_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
