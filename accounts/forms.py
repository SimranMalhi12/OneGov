from django import forms
from django.conf import settings
from django.contrib.auth.models import User
import re
from .models import CitizenProfile, AdminProfile


class CitizenRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create strong password'}),
        min_length=6,
        label="Password"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm your password'}),
        min_length=6,
        label="Confirm Password"
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name as per Aadhaar'}),
        label="Full Name"
    )
    phone_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit Mobile Number'}),
        label="Mobile Number"
    )
    aadhaar_number = forms.CharField(
        max_length=12,
        min_length=12,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12-digit Aadhaar Number (demo)'}),
        label="Aadhaar Number (Simulated)"
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose unique username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
        }

    def clean_confirm_password(self):
        p1 = self.cleaned_data.get('password')
        p2 = self.cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Passwords do not match.")
        return p2

    def clean_aadhaar_number(self):
        aadhaar = self.cleaned_data.get('aadhaar_number', '').strip()
        if not aadhaar.isdigit() or len(aadhaar) != 12:
            raise forms.ValidationError("Aadhaar must be a 12-digit numeric number.")
        return aadhaar


class AdminRegistrationForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Official Full Name'}),
        label="Full Name"
    )
    official_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Official government email (e.g. name@gov.in)'}),
        label="Official Email Address"
    )
    phone_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit Indian mobile number'}),
        label="Mobile Number"
    )
    username = forms.CharField(
        max_length=30,
        min_length=4,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose unique username (4-30 chars)'}),
        label="Username"
    )
    employee_id = forms.CharField(
        max_length=60,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. GOV-DEL-2026-0412'}),
        label="Government Employee / Dept ID"
    )
    department_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Revenue Department'}),
        label="Department Name"
    )
    designation = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Nodal Officer / Tehsildar'}),
        label="Designation / Position"
    )
    id_card_photo = forms.FileField(
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png'}),
        label="Government ID Card Photo"
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Min 8 chars (A-Z, a-z, 0-9, symbol)', 'id': 'id_admin_password'}),
        min_length=8,
        label="Password"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm your password', 'id': 'id_admin_confirm_password'}),
        min_length=8,
        label="Confirm Password"
    )
    certify = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'adminCertifyCheck'}),
        label="Official Certification"
    )

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        if not re.match(r'^[6-9]\d{9}$', phone):
            raise forms.ValidationError("Enter a valid 10-digit Indian mobile number starting with 6-9.")
        return phone

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if not re.match(r'^[A-Za-z][A-Za-z0-9._-]{3,29}$', username):
            raise forms.ValidationError("Username must be 4-30 chars, start with a letter, and contain only letters, digits, ., -, _.")
        if username.lower() == settings.SUPERADMIN_USERNAME.lower():
            raise forms.ValidationError("This username is reserved for the SuperAdmin authority.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("An account with this username already exists.")
        return username

    def clean_employee_id(self):
        emp_id = self.cleaned_data.get('employee_id', '').strip()
        if AdminProfile.objects.filter(employee_id__iexact=emp_id).exists():
            raise forms.ValidationError("This Government Employee / Dept ID is already registered.")
        return emp_id

    def clean_id_card_photo(self):
        photo = self.cleaned_data.get('id_card_photo')
        if not photo:
            raise forms.ValidationError("Please upload your official Government ID Card photo.")
        ext = photo.name.rsplit('.', 1)[-1].lower() if '.' in photo.name else ''
        if ext not in {'jpg', 'jpeg', 'png'}:
            raise forms.ValidationError("Only JPG, JPEG, and PNG images are allowed.")
        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Government ID Card photo must not exceed 5 MB.")
        return photo

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        if len(password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long.")
        if not re.search(r'[A-Z]', password):
            raise forms.ValidationError("Password must include at least one uppercase letter (A-Z).")
        if not re.search(r'[a-z]', password):
            raise forms.ValidationError("Password must include at least one lowercase letter (a-z).")
        if not re.search(r'\d', password):
            raise forms.ValidationError("Password must include at least one number (0-9).")
        if not re.search(r'[^A-Za-z0-9]', password):
            raise forms.ValidationError("Password must include at least one special character (e.g. !@#$%).")
        return password

    def clean_confirm_password(self):
        p1 = self.cleaned_data.get('password')
        p2 = self.cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Passwords do not match.")
        return p2


class CitizenProfileForm(forms.ModelForm):
    class Meta:
        model = CitizenProfile
        fields = [
            'full_name', 'phone_number', 'aadhaar_number', 'date_of_birth', 'gender',
            'father_or_spouse_name', 'address_line', 'district', 'state', 'pincode',
            'annual_income', 'category', 'education_level', 'occupation',
            'institution_or_employer'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'aadhaar_number': forms.TextInput(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'father_or_spouse_name': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'district': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'annual_income': forms.NumberInput(attrs={'class': 'form-control', 'step': '1000'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'education_level': forms.Select(attrs={'class': 'form-select'}),
            'occupation': forms.TextInput(attrs={'class': 'form-control'}),
            'institution_or_employer': forms.TextInput(attrs={'class': 'form-control'}),
        }
