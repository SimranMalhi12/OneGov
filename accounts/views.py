from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CitizenRegistrationForm, AdminRegistrationForm, CitizenProfileForm
from .models import CitizenProfile, AdminProfile
from .decorators import is_superadmin_user, is_verified_admin_user


def ensure_fixed_superadmin():
    """Ensure the single fixed SuperAdmin user exists and matches configured credentials."""
    user, _ = User.objects.get_or_create(
        username=settings.SUPERADMIN_USERNAME,
        defaults={
            'email': 'superadmin@onegov.gov.in',
            'first_name': 'Central',
            'last_name': 'SuperAdmin',
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
        }
    )
    updated = False
    if not user.is_staff or not user.is_superuser or not user.is_active:
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        updated = True
    if not user.check_password(settings.SUPERADMIN_PASSWORD):
        user.set_password(settings.SUPERADMIN_PASSWORD)
        updated = True
    if updated:
        user.save()

    profile, _ = CitizenProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'SUPERADMIN', 'full_name': 'Central SuperAdmin Authority'}
    )
    if profile.role != 'SUPERADMIN':
        profile.role = 'SUPERADMIN'
        if not profile.full_name:
            profile.full_name = 'Central SuperAdmin Authority'
        profile.save()
    return user


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        form = CitizenRegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            full_name = form.cleaned_data['full_name']
            phone_number = form.cleaned_data['phone_number']
            aadhaar_number = form.cleaned_data['aadhaar_number']

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=full_name.split()[0] if full_name else '',
                last_name=' '.join(full_name.split()[1:]) if full_name and len(full_name.split()) > 1 else ''
            )

            profile = user.citizen_profile
            profile.role = 'CITIZEN'
            profile.full_name = full_name
            profile.phone_number = phone_number
            profile.aadhaar_number = aadhaar_number
            profile.save()

            login(request, user)
            messages.success(request, f"Welcome to OneGov, {full_name or username}! Your citizen account has been created.")
            return redirect('dashboard_router')
    else:
        form = CitizenRegistrationForm()

    return render(request, 'register.html', {'form': form})


def admin_register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        form = AdminRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            full_name = form.cleaned_data['full_name']
            official_email = form.cleaned_data['official_email']
            phone_number = form.cleaned_data['phone_number']
            username = form.cleaned_data['username']
            employee_id = form.cleaned_data['employee_id']
            department_name = form.cleaned_data['department_name']
            designation = form.cleaned_data['designation']
            id_card_photo = form.cleaned_data['id_card_photo']
            password = form.cleaned_data['password']

            user = User.objects.create_user(
                username=username,
                email=official_email,
                password=password,
                first_name=full_name.split()[0] if full_name else '',
                last_name=' '.join(full_name.split()[1:]) if full_name and len(full_name.split()) > 1 else '',
                is_staff=False,
                is_active=True,
            )

            profile = user.citizen_profile
            profile.role = 'ADMIN'
            profile.full_name = full_name
            profile.phone_number = phone_number
            profile.save()

            AdminProfile.objects.create(
                user=user,
                full_name=full_name,
                official_email=official_email,
                phone_number=phone_number,
                employee_id=employee_id,
                department_name=department_name,
                designation=designation,
                id_card_photo=id_card_photo,
                verification_status='PENDING',
            )

            messages.success(
                request,
                f"Administration registration submitted for {full_name}! Your account is currently in Pending Verification status until verified by the SuperAdmin."
            )
            return redirect('admin_login')
    else:
        form = AdminRegistrationForm()

    return render(request, 'admin_register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            admin_profile = getattr(user, 'admin_profile', None)
            if admin_profile is not None:
                if admin_profile.verification_status == 'PENDING':
                    messages.warning(
                        request,
                        "Your Administration account is currently Pending Verification. A SuperAdmin must verify your Government ID Card before you can sign in."
                    )
                    return render(request, 'login.html')
                if admin_profile.verification_status == 'REJECTED':
                    reason = f" Reason: {admin_profile.verification_remarks}" if admin_profile.verification_remarks else ""
                    messages.error(
                        request,
                        f"Your Administration registration was rejected by the SuperAdmin.{reason}"
                    )
                    return render(request, 'login.html')

            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('dashboard_router')
        else:
            messages.error(request, "Invalid username or password. Please verify your credentials.")

    return render(request, 'login.html')


def admin_login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, "Invalid administration username or password. Please verify your credentials.")
            return render(request, 'admin_login.html')

        if is_superadmin_user(user):
            messages.info(request, "SuperAdmin credentials detected. Please sign in through the SuperAdmin Portal.")
            return redirect('superadmin_login')

        admin_profile = getattr(user, 'admin_profile', None)
        if admin_profile is not None:
            if admin_profile.verification_status == 'PENDING':
                messages.warning(
                    request,
                    "Your Administration account is Pending Verification. Access will remain inactive until the SuperAdmin verifies your uploaded Government ID Card."
                )
                return render(request, 'admin_login.html')
            if admin_profile.verification_status == 'REJECTED':
                reason = f" Remarks: {admin_profile.verification_remarks}" if admin_profile.verification_remarks else ""
                messages.error(
                    request,
                    f"Your Administration registration was rejected by the SuperAdmin.{reason}"
                )
                return render(request, 'admin_login.html')
            if admin_profile.verification_status == 'VERIFIED':
                login(request, user)
                messages.success(request, f"Welcome to the Administration Portal, {admin_profile.full_name}!")
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('admin_dashboard')

        # Fallback for pre-existing verified staff/superuser admins
        profile = getattr(user, 'citizen_profile', None)
        if (profile and profile.role == 'ADMIN') or user.is_staff or user.is_superuser:
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('admin_dashboard')

        messages.error(request, "This portal is restricted to registered Administration Officers. Please use Citizen Sign In.")

    return render(request, 'admin_login.html')


def superadmin_login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        if username == settings.SUPERADMIN_USERNAME and password == settings.SUPERADMIN_PASSWORD:
            superadmin_user = ensure_fixed_superadmin()
            login(request, superadmin_user)
            messages.success(request, "Signed in to Central SuperAdmin Authority Console.")
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('superadmin_dashboard')
        else:
            messages.error(request, "Invalid SuperAdmin ID or password. Only the fixed SuperAdmin credentials are authorized.")

    return render(request, 'superadmin_login.html')


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out securely from OneGov.")
    return redirect('landing')


@login_required
def dashboard_router(request):
    if is_superadmin_user(request.user):
        return redirect('superadmin_dashboard')
    if is_verified_admin_user(request.user):
        return redirect('admin_dashboard')
    return redirect('citizen_dashboard')


@login_required
def profile_view(request):
    profile = request.user.citizen_profile
    if request.method == 'POST':
        form = CitizenProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your centralized citizen profile has been updated. All integrated departments now have access to your verified details.")
            return redirect('profile')
    else:
        form = CitizenProfileForm(instance=profile)

    return render(request, 'profile.html', {
        'profile': profile,
        'form': form,
    })
