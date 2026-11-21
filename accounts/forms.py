from django import forms
from django.contrib.auth.models import User
from .models import CitizenProfile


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
    role = forms.ChoiceField(
        choices=CitizenProfile.ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Account Role",
        initial='CITIZEN'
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
