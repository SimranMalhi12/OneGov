import os
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


def validate_file_extension(value):
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    if ext not in valid_extensions:
        raise ValidationError('Unsupported file extension. Only PDF, JPG, JPEG, and PNG files are accepted.')

def validate_file_size(value):
    filesize = value.size
    max_size = 5 * 1024 * 1024  # 5 MB
    if filesize > max_size:
        raise ValidationError('Maximum file size exceeded. Documents must be less than 5 MB.')


class Document(models.Model):
    DOCUMENT_TYPE_CHOICES = [
        ('Aadhaar Card', 'Aadhaar Card (UIDAI)'),
        ('Income Certificate', 'Income Certificate (Revenue)'),
        ('Residence Certificate', 'Residence / Domicile Certificate'),
        ('Educational Marksheet', 'Educational Certificate / Marksheet'),
        ('Driving Licence', 'Driving Licence / Learner Permit'),
        ('Health Card', 'Health Card / ABHA ID / Medical Record'),
        ('Passport Photograph', 'Passport Size Photograph'),
        ('Citizen Signature', 'Citizen Digital Signature Specimen'),
        ('Other Supporting Document', 'Other Supporting Document'),
    ]

    citizen = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=100, choices=DOCUMENT_TYPE_CHOICES)
    title = models.CharField(max_length=200, help_text="Descriptive title of document")
    document_number = models.CharField(max_length=100, blank=True, help_text="Certificate / Document ID No.")
    issued_by = models.CharField(max_length=150, blank=True, help_text="Issuing Authority (e.g. UIDAI, Tehsildar)")
    issue_date = models.DateField(null=True, blank=True)
    file = models.FileField(
        upload_to='citizen_documents/%Y/%m/',
        validators=[validate_file_extension, validate_file_size]
    )
    file_type = models.CharField(max_length=10, blank=True)
    file_size_kb = models.PositiveIntegerField(default=0)
    is_reusable = models.BooleanField(default=True, help_text="Can be reused across all department applications")
    reuse_count = models.PositiveIntegerField(default=0, help_text="Times this document has been cross-referenced")
    is_verified = models.BooleanField(default=True, help_text="Simulated DigiLocker cryptographic verification")
    verification_hash = models.CharField(max_length=64, blank=True, help_text="Simulated SHA256 integrity hash")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.citizen.username} - {self.document_type} ({self.title})"

    def save(self, *args, **kwargs):
        if self.file:
            ext = os.path.splitext(self.file.name)[1].lower().replace('.', '')
            self.file_type = ext.upper()
            if hasattr(self.file, 'size') and self.file.size:
                self.file_size_kb = int(self.file.size / 1024)
            if not self.verification_hash:
                import hashlib
                token = f"{self.citizen.id}-{self.document_type}-{self.title}"
                self.verification_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()[:16].upper()
        super().save(*args, **kwargs)

    @property
    def is_image(self):
        return self.file_type in ['JPG', 'JPEG', 'PNG']

    @property
    def is_pdf(self):
        return self.file_type == 'PDF'
