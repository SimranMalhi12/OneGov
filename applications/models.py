import random
import string
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from departments.models import Department, GovernmentService
from documents.models import Document


def generate_application_id(department_code='GEN'):
    year = timezone.now().year
    prefix = department_code[:3].upper()
    digits = ''.join(random.choices(string.digits, k=5))
    return f"OG-{year}-{prefix}-{digits}"


class Application(models.Model):
    STATUS_CHOICES = [
        ('SUBMITTED', 'Submitted'),
        ('UNDER_REVIEW', 'Under Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    application_id = models.CharField(max_length=30, unique=True, db_index=True)
    citizen = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='applications')
    service = models.ForeignKey(GovernmentService, on_delete=models.CASCADE, related_name='applications')
    
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='SUBMITTED')
    
    # Snapshot of reusable citizen profile + specific application form fields
    applicant_data = models.JSONField(default=dict, blank=True)
    
    # Interoperability metric: how many fields were auto-populated from shared profile
    reused_fields_count = models.PositiveIntegerField(default=0)
    
    # Documents attached from reusable repository
    documents = models.ManyToManyField(Document, blank=True, related_name='attached_applications')
    
    admin_remarks = models.TextField(blank=True, default="Application submitted and queued for departmental scrutiny.")
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_applications')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    submission_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submission_date']

    def __str__(self):
        return f"{self.application_id} - {self.service.name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.application_id:
            dept_code = self.department.code if self.department else 'GEN'
            new_id = generate_application_id(dept_code)
            while Application.objects.filter(application_id=new_id).exists():
                new_id = generate_application_id(dept_code)
            self.application_id = new_id
        super().save(*args, **kwargs)

    @property
    def status_badge_class(self):
        mapping = {
            'SUBMITTED': 'badge-submitted',
            'UNDER_REVIEW': 'badge-review',
            'APPROVED': 'badge-approved',
            'REJECTED': 'badge-rejected',
        }
        return mapping.get(self.status, 'bg-secondary')

    @property
    def status_icon(self):
        mapping = {
            'SUBMITTED': 'fa-paper-plane',
            'UNDER_REVIEW': 'fa-clock-rotate-left',
            'APPROVED': 'fa-circle-check',
            'REJECTED': 'fa-circle-xmark',
        }
        return mapping.get(self.status, 'fa-circle-info')


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='status_history')
    status = models.CharField(max_length=25, choices=Application.STATUS_CHOICES)
    stage_title = models.CharField(max_length=150, blank=True)
    remarks = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.application.application_id} - {self.status} at {self.timestamp}"


class InteroperabilityLog(models.Model):
    ACTION_CHOICES = [
        ('PROFILE_FETCH', 'Unified Profile Retrieval'),
        ('DIGILOCKER_PULL', 'DigiLocker Reusable Document Pull'),
        ('IDENTITY_AUTH', 'UIDAI Identity Verification'),
        ('INCOME_VERIFY', 'Revenue Income Cross-Check'),
        ('TRANSPORT_SYNC', 'Parivahan License Interop'),
        ('HEALTH_ABHA_LINK', 'ABDM Health Benefit Registry'),
        ('EDUCATION_ACADEMIC_PULL', 'Academic Bank of Credits Data Sharing'),
    ]

    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('WARNING', 'Degraded / Retried'),
        ('FAILED', 'Failed'),
    ]

    application = models.ForeignKey(Application, on_delete=models.SET_NULL, null=True, blank=True, related_name='interop_logs')
    source_department = models.CharField(max_length=100)
    target_department = models.CharField(max_length=100)
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SUCCESS')
    latency_ms = models.PositiveIntegerField(default=120)
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.status}] {self.source_department} -> {self.target_department} ({self.action_type})"
