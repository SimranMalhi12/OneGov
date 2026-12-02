from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.utils import timezone
from accounts.decorators import citizen_required, admin_required, superadmin_required
from accounts.models import AdminProfile
from departments.models import Department, GovernmentService
from applications.models import Application, InteroperabilityLog
from documents.models import Document


def landing_view(request):
    if request.user.is_authenticated:
        # If user visits landing while logged in, let them access dashboard router easily or view landing
        pass

    departments = Department.objects.filter(is_active=True).prefetch_related('services')
    total_services = GovernmentService.objects.filter(is_active=True).count()
    total_citizens = User.objects.filter(is_staff=False, is_superuser=False).count()
    total_apps = Application.objects.count()

    return render(request, 'landing.html', {
        'departments': departments,
        'total_services': total_services,
        'total_citizens': total_citizens,
        'total_apps': total_apps,
    })


@citizen_required
def citizen_dashboard_view(request):
    user = request.user
    profile = getattr(user, 'citizen_profile', None)

    # Citizen application stats
    user_apps = Application.objects.filter(citizen=user)
    total_apps = user_apps.count()
    pending_apps = user_apps.filter(status__in=['SUBMITTED', 'UNDER_REVIEW']).count()
    approved_apps = user_apps.filter(status='APPROVED').count()
    rejected_apps = user_apps.filter(status='REJECTED').count()

    recent_apps = user_apps.select_related('service', 'department').order_by('-submission_date')[:6]

    # Documents metrics
    user_docs = Document.objects.filter(citizen=user)
    total_docs = user_docs.count()
    reused_docs_count = sum(doc.reuse_count for doc in user_docs)

    # Smart Service Recommendation Engine based on citizen profile
    recommended_services = []
    if profile:
        all_services = GovernmentService.objects.filter(is_active=True).select_related('department')
        applied_service_ids = set(user_apps.values_list('service_id', flat=True))

        for s in all_services:
            if s.id in applied_service_ids:
                continue

            reason = None
            if profile.annual_income and profile.annual_income <= 300000 and s.code in ['EDU_SCHOLARSHIP', 'REV_INCOME_CERT', 'HLT_AYUSHMAN_REG']:
                reason = "Eligible based on annual income criteria (< ₹3,00,000)"
            elif profile.education_level in ['12th', 'Diploma', 'Undergraduate'] and s.code in ['EDU_SCHOLARSHIP', 'EDU_DEGREE_CERT']:
                reason = "Recommended for enrolled students & higher education"
            elif profile.category in ['OBC', 'SC', 'ST', 'EWS'] and s.code in ['EDU_SCHOLARSHIP', 'REV_RESIDENCE_CERT']:
                reason = "Priority welfare quota applicable"
            elif s.code == 'TRN_DRIVING_LICENCE':
                reason = "Essential civic license for adult citizens"

            if reason:
                recommended_services.append({
                    'service': s,
                    'reason': reason
                })

        # Fallback if no specific condition met
        if not recommended_services:
            for s in all_services[:3]:
                if s.id not in applied_service_ids:
                    recommended_services.append({
                        'service': s,
                        'reason': "Frequently accessed national citizen service"
                    })

    departments = Department.objects.filter(is_active=True)

    return render(request, 'citizen_dashboard.html', {
        'profile': profile,
        'total_apps': total_apps,
        'pending_apps': pending_apps,
        'approved_apps': approved_apps,
        'rejected_apps': rejected_apps,
        'recent_apps': recent_apps,
        'total_docs': total_docs,
        'reused_docs_count': reused_docs_count,
        'recommended_services': recommended_services[:4],
        'departments': departments,
    })


@admin_required
def admin_dashboard_view(request):
    total_citizens = User.objects.filter(citizen_profile__role='CITIZEN').count()
    all_apps = Application.objects.all()

    total_apps = all_apps.count()
    pending_apps = all_apps.filter(status__in=['SUBMITTED', 'UNDER_REVIEW']).count()
    approved_apps = all_apps.filter(status='APPROVED').count()
    rejected_apps = all_apps.filter(status='REJECTED').count()

    # Department-wise breakdown
    departments = Department.objects.filter(is_active=True)
    dept_stats = []
    for dept in departments:
        dept_app_count = Application.objects.filter(department=dept).count()
        dept_approved = Application.objects.filter(department=dept, status='APPROVED').count()
        dept_pending = Application.objects.filter(department=dept, status__in=['SUBMITTED', 'UNDER_REVIEW']).count()
        dept_stats.append({
            'department': dept,
            'total': dept_app_count,
            'approved': dept_approved,
            'pending': dept_pending,
        })

    # Filterable applications table
    selected_dept_id = request.GET.get('dept', '')
    selected_status = request.GET.get('status', '')
    search_q = request.GET.get('q', '').strip()

    filtered_apps = all_apps.select_related('citizen', 'department', 'service').order_by('-submission_date')

    if selected_dept_id:
        filtered_apps = filtered_apps.filter(department_id=selected_dept_id)
    if selected_status:
        filtered_apps = filtered_apps.filter(status=selected_status)
    if search_q:
        filtered_apps = filtered_apps.filter(
            Q(application_id__icontains=search_q) |
            Q(citizen__username__icontains=search_q) |
            Q(citizen__first_name__icontains=search_q) |
            Q(service__name__icontains=search_q)
        )

    # Status choices for modal quick actions
    status_choices = Application.STATUS_CHOICES

    return render(request, 'admin_dashboard.html', {
        'total_citizens': total_citizens,
        'total_apps': total_apps,
        'pending_apps': pending_apps,
        'approved_apps': approved_apps,
        'rejected_apps': rejected_apps,
        'dept_stats': dept_stats,
        'applications': filtered_apps,
        'departments': departments,
        'selected_dept': selected_dept_id,
        'selected_status': selected_status,
        'search_q': search_q,
        'status_choices': status_choices,
    })


@admin_required
def interop_monitor_view(request):
    """
    Hackathon Innovation: Integration Monitoring Dashboard
    Displays simulated API communication telemetry, gateways status, latency, and logs.
    """
    recent_logs = InteroperabilityLog.objects.select_related('application').order_by('-timestamp')[:50]
    total_logs = InteroperabilityLog.objects.count()
    success_logs = InteroperabilityLog.objects.filter(status='SUCCESS').count()
    success_rate = round((success_logs / total_logs * 100), 1) if total_logs > 0 else 99.8

    # Department connectivity simulation
    gateways = [
        {'name': 'UIDAI Central Identity Grid', 'dept': 'Identity Services', 'status': 'ONLINE', 'ping': '48ms', 'uptime': '99.98%'},
        {'name': 'DigiLocker Reusable Document Vault', 'dept': 'Digital Locker Authority', 'status': 'ONLINE', 'ping': '62ms', 'uptime': '100%'},
        {'name': 'Sarathi & Vahan National Registry', 'dept': 'Transport Department', 'status': 'ONLINE', 'ping': '74ms', 'uptime': '99.94%'},
        {'name': 'State Revenue & Land Records Engine', 'dept': 'Revenue Department', 'status': 'ONLINE', 'ping': '89ms', 'uptime': '99.91%'},
        {'name': 'Academic Bank of Credits (ABC)', 'dept': 'Education Department', 'status': 'ONLINE', 'ping': '55ms', 'uptime': '99.96%'},
        {'name': 'Ayushman Bharat Digital Mission (ABDM)', 'dept': 'Health Department', 'status': 'ONLINE', 'ping': '67ms', 'uptime': '99.95%'},
    ]

    return render(request, 'interoperability_monitor.html', {
        'logs': recent_logs,
        'total_logs': total_logs,
        'success_rate': success_rate,
        'gateways': gateways,
    })


@superadmin_required
def superadmin_dashboard_view(request):
    all_admins = AdminProfile.objects.select_related('user', 'verified_by').all()

    total_admins = all_admins.count()
    pending_admins = all_admins.filter(verification_status='PENDING').count()
    verified_admins = all_admins.filter(verification_status='VERIFIED').count()
    rejected_admins = all_admins.filter(verification_status='REJECTED').count()

    selected_status = request.GET.get('status', '').strip()
    search_q = request.GET.get('q', '').strip()

    filtered_admins = all_admins
    if selected_status in dict(AdminProfile.VERIFICATION_STATUS_CHOICES):
        filtered_admins = filtered_admins.filter(verification_status=selected_status)
    if search_q:
        filtered_admins = filtered_admins.filter(
            Q(full_name__icontains=search_q) |
            Q(user__username__icontains=search_q) |
            Q(employee_id__icontains=search_q) |
            Q(department_name__icontains=search_q) |
            Q(designation__icontains=search_q) |
            Q(official_email__icontains=search_q)
        )

    return render(request, 'superadmin_dashboard.html', {
        'admins': filtered_admins,
        'total_admins': total_admins,
        'pending_admins': pending_admins,
        'verified_admins': verified_admins,
        'rejected_admins': rejected_admins,
        'selected_status': selected_status,
        'search_q': search_q,
    })


@superadmin_required
def superadmin_verify_admin_view(request, admin_id):
    admin_profile = get_object_or_404(AdminProfile.objects.select_related('user'), id=admin_id)

    if request.method == 'POST':
        action = request.POST.get('action', '').strip()
        remarks = request.POST.get('remarks', '').strip()

        if action not in dict(AdminProfile.VERIFICATION_STATUS_CHOICES):
            messages.error(request, "Invalid verification action selected.")
            return redirect('superadmin_dashboard')

        admin_profile.verification_status = action
        admin_profile.verification_remarks = remarks

        if action == 'VERIFIED':
            admin_profile.verified_by = request.user
            admin_profile.verified_at = timezone.now()
            admin_profile.user.is_staff = True
            admin_profile.user.is_active = True
            admin_profile.user.save()
            messages.success(
                request,
                f"Administrator '{admin_profile.full_name}' ({admin_profile.employee_id}) has been VERIFIED and can now sign in to the Administration Portal."
            )
        elif action == 'REJECTED':
            admin_profile.verified_by = request.user
            admin_profile.verified_at = timezone.now()
            admin_profile.user.is_staff = False
            admin_profile.user.save()
            messages.warning(
                request,
                f"Administrator '{admin_profile.full_name}' ({admin_profile.employee_id}) has been REJECTED."
            )
        else:
            admin_profile.verified_by = None
            admin_profile.verified_at = None
            admin_profile.user.is_staff = False
            admin_profile.user.save()
            messages.info(
                request,
                f"Administrator '{admin_profile.full_name}' has been moved back to Pending Verification."
            )

        admin_profile.save()

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('superadmin_dashboard')


@superadmin_required
def superadmin_delete_admin_view(request, admin_id):
    admin_profile = get_object_or_404(AdminProfile.objects.select_related('user'), id=admin_id)
    if request.method == 'POST':
        full_name = admin_profile.full_name
        emp_id = admin_profile.employee_id
        if admin_profile.id_card_photo:
            admin_profile.id_card_photo.delete(save=False)
        admin_user = admin_profile.user
        admin_user.delete()
        messages.success(request, f"Administration account '{full_name}' ({emp_id}) has been removed.")
    return redirect('superadmin_dashboard')


@superadmin_required
def superadmin_view_id_card(request, admin_id):
    admin_profile = get_object_or_404(AdminProfile, id=admin_id)
    if not admin_profile.id_card_photo:
        raise Http404("Government ID card image not found.")
    return FileResponse(admin_profile.id_card_photo.open('rb'))
