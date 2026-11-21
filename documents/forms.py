from django import forms
from .models import Document


class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['document_type', 'title', 'document_number', 'issued_by', 'issue_date', 'file', 'is_reusable']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Aadhaar e-Card / 12th Marksheet'}),
            'document_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 9821-4432-1120 or CERT/2025/889'}),
            'issued_by': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., UIDAI / Revenue Department / CBSE'}),
            'issue_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'}),
            'is_reusable': forms.CheckboxInput(attrs={'class': 'form-check-input', 'checked': True}),
        }
