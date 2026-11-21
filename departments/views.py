from django.shortcuts import render, get_object_or_404
from .models import Department, GovernmentService


def services_list_view(request):
    department_code = request.GET.get('dept', '')
    query = request.GET.get('q', '').strip()
    
    departments = Department.objects.filter(is_active=True).prefetch_related('services')
    services = GovernmentService.objects.filter(is_active=True).select_related('department')

    if department_code:
        services = services.filter(department__code=department_code)

    if query:
        services = services.filter(
            name__icontains=query
        ) | services.filter(
            short_description__icontains=query
        ) | services.filter(
            department__name__icontains=query
        )

    selected_dept = None
    if department_code:
        selected_dept = departments.filter(code=department_code).first()

    return render(request, 'services.html', {
        'departments': departments,
        'services': services,
        'selected_dept': selected_dept,
        'selected_code': department_code,
        'query': query,
    })


def department_detail_view(request, dept_code):
    department = get_object_or_404(Department, code=dept_code, is_active=True)
    services = department.services.filter(is_active=True)
    return render(request, 'department_detail.html', {
        'department': department,
        'services': services,
    })


def service_detail_view(request, service_code):
    service = get_object_or_404(GovernmentService, code=service_code, is_active=True)
    return render(request, 'service_detail.html', {
        'service': service,
    })
