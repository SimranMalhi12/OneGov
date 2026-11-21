from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.db.models import Q
from departments.models import GovernmentService, Department
from documents.models import Document
from .models import Application, ApplicationStatusHistory, InteroperabilityLog
from .services import InteroperabilityService
from accounts.decorators import admin_required


@login_required
def apply_service_view(request, service_code):
    service = get_object_or_404(GovernmentService, code=service_code, is_active=True)
    citizen_profile = getattr(request.user, 'citizen_profile', None)

    # Check document reusability against service requirements
    doc_reusability = InteroperabilityService.get_document_reusability_status(request.user, service)
    shared_demographics = InteroperabilityService.get_citizen_profile_snapshot(request.user)

    if request.method == 'POST':
        # Collect service-specific form fields
        form_data = {}
        for item in (service.form_config or []):
            field_name = item.get('name')
            if field_name:
                form_data[field_name] = request.POST.get(field_name, '').strip()

        # Additional common form fields that citizen may optionally override or provide
        service_notes = request.POST.get('applicant_declaration_remarks', '').strip()
        if service_notes:
            form_data['declaration_remarks'] = service_notes

        # Collect selected reusable document IDs
        selected_doc_ids = request.POST.getlist('selected_documents')

        # Collect newly uploaded files (if any required documents were missing)
        new_files = {}
        for req_type in doc_reusability['missing_docs']:
            field_key = f"upload_{req_type.replace(' ', '_').lower()}"
            if field_key in request.FILES:
                new_files[req_type] = request.FILES[field_key]

        # Submit via shared service layer
        try:
            application = InteroperabilityService.process_application_submission(
                user=request.user,
                service=service,
                form_data=form_data,
                selected_doc_ids=selected_doc_ids,
                new_files=new_files
            )
            messages.success(
                request,
                f"Application {application.application_id} submitted successfully! "
                f"Unified Data Grid verified {application.reused_fields_count} profile parameters automatically."
            )
            return redirect('application_detail', application_id=application.application_id)
        except Exception as e:
            messages.error(request, f"Error processing application: {str(e)}")

    return render(request, 'application_form.html', {
        'service': service,
        'profile': citizen_profile,
        'demographics': shared_demographics,
        'doc_reusability': doc_reusability,
    })


@login_required
def my_applications_view(request):
    dept_id = request.GET.get('dept', '')
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()

    applications = Application.objects.filter(citizen=request.user).select_related('service', 'department')

    if dept_id:
        applications = applications.filter(department_id=dept_id)
    if status:
        applications = applications.filter(status=status)
    if query:
        applications = applications.filter(
            Q(application_id__icontains=query) |
            Q(service__name__icontains=query) |
            Q(department__name__icontains=query)
        )

    departments = Department.objects.filter(is_active=True)

    return render(request, 'my_applications.html', {
        'applications': applications,
        'departments': departments,
        'selected_dept': dept_id,
        'selected_status': status,
        'query': query,
    })


@login_required
def application_detail_view(request, application_id):
    application = get_object_or_404(
        Application.objects.select_related('citizen', 'department', 'service', 'reviewed_by').prefetch_related('documents', 'status_history'),
        application_id=application_id
    )

    profile = getattr(request.user, 'citizen_profile', None)
    is_admin = (profile and profile.role == 'ADMIN') or request.user.is_staff or request.user.is_superuser

    # Security check: only the applicant citizen or an administrator can view
    if application.citizen != request.user and not is_admin:
        return HttpResponseForbidden("Unauthorized access to this government application record.")

    history = application.status_history.all().order_by('timestamp')
    interop_logs = application.interop_logs.all().order_by('-timestamp')

    return render(request, 'application_detail.html', {
        'application': application,
        'history': history,
        'interop_logs': interop_logs,
        'is_admin': is_admin,
    })


def track_application_view(request, application_id=None):
    search_id = (application_id or request.GET.get('app_id', '')).strip().upper()
    application = None
    history = []
    interop_logs = []

    if search_id:
        application = Application.objects.filter(application_id=search_id).select_related('department', 'service', 'reviewed_by').prefetch_related('documents').first()
        if application:
            history = application.status_history.all().order_by('timestamp')
            interop_logs = application.interop_logs.all().order_by('-timestamp')
        else:
            messages.warning(request, f"No application found with ID '{search_id}'. Please check the format (e.g. OG-2026-EDU-12345).")

    return render(request, 'track_application.html', {
        'application': application,
        'history': history,
        'interop_logs': interop_logs,
        'search_id': search_id,
    })


@admin_required
def admin_review_application_view(request, application_id):
    application = get_object_or_404(Application, application_id=application_id)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        remarks = request.POST.get('admin_remarks', '').strip()

        if new_status in dict(Application.STATUS_CHOICES):
            InteroperabilityService.update_application_status(
                application=application,
                new_status=new_status,
                remarks=remarks or f"Application status updated to {new_status} by Nodal Officer.",
                officer_user=request.user
            )
            messages.success(request, f"Application {application.application_id} updated to '{new_status}' successfully.")
        else:
            messages.error(request, "Invalid status choice selected.")

        next_url = request.POST.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('admin_dashboard')

    return redirect('application_detail', application_id=application.application_id)
