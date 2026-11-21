from departments.models import Department
from applications.models import Application


def onegov_global_context(request):
    context = {
        'all_departments': Department.objects.filter(is_active=True).prefetch_related('services'),
        'user_role': 'ANONYMOUS',
        'is_citizen': False,
        'is_admin_user': False,
        'citizen_profile': None,
        'unread_applications_count': 0,
    }

    if request.user.is_authenticated:
        profile = getattr(request.user, 'citizen_profile', None)
        context['citizen_profile'] = profile
        if profile and profile.role == 'ADMIN' or request.user.is_staff or request.user.is_superuser:
            context['user_role'] = 'ADMIN'
            context['is_admin_user'] = True
            context['pending_admin_count'] = Application.objects.filter(status__in=['SUBMITTED', 'UNDER_REVIEW']).count()
        else:
            context['user_role'] = 'CITIZEN'
            context['is_citizen'] = True
            context['my_pending_count'] = Application.objects.filter(citizen=request.user, status__in=['SUBMITTED', 'UNDER_REVIEW']).count()

    return context
