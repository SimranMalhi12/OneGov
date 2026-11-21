from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CitizenRegistrationForm, CitizenProfileForm
from .models import CitizenProfile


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
            role = form.cleaned_data['role']

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=full_name.split()[0] if full_name else '',
                last_name=' '.join(full_name.split()[1:]) if full_name and len(full_name.split()) > 1 else ''
            )

            if role == 'ADMIN':
                user.is_staff = True
                user.save()

            # Profile is auto-created by post_save signal, now update profile fields
            profile = user.citizen_profile
            profile.role = role
            profile.full_name = full_name
            profile.phone_number = phone_number
            profile.aadhaar_number = aadhaar_number
            profile.save()

            login(request, user)
            messages.success(request, f"Welcome to OneGov, {full_name or username}! Your account has been created.")
            return redirect('dashboard_router')
    else:
        form = CitizenRegistrationForm()

    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('dashboard_router')
        else:
            messages.error(request, "Invalid username or password. Please verify your credentials.")

    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out securely from OneGov.")
    return redirect('landing')


@login_required
def dashboard_router(request):
    profile = getattr(request.user, 'citizen_profile', None)
    if (profile and profile.role == 'ADMIN') or request.user.is_staff or request.user.is_superuser:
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
