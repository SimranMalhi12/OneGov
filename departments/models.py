from django.db import models


class Department(models.Model):
    CODE_CHOICES = [
        ('IDENTITY', 'Identity Services (UIDAI/DigiLocker)'),
        ('EDUCATION', 'Education Department'),
        ('TRANSPORT', 'Transport Department (Parivahan)'),
        ('REVENUE', 'Revenue Department'),
        ('HEALTH', 'Health & Family Welfare (ABHA/ABDM)'),
    ]

    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=30, unique=True, choices=CODE_CHOICES)
    ministry = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='fa-building', help_text="FontAwesome icon class")
    badge_color = models.CharField(max_length=20, default='#003366', help_text="Brand hex color")
    sla_days = models.PositiveIntegerField(default=3, help_text="Standard processing turnaround in days")
    api_endpoint_simulated = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def total_services(self):
        return self.services.filter(is_active=True).count()


class GovernmentService(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    short_description = models.CharField(max_length=255)
    full_description = models.TextField()
    eligibility_criteria = models.TextField(blank=True)
    processing_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    sla_days = models.PositiveIntegerField(default=3)
    icon = models.CharField(max_length=50, default='fa-file-lines')
    
    # List of document types required: e.g. ["Aadhaar Card", "Income Certificate"]
    required_document_types = models.JSONField(default=list, blank=True)
    
    # Specific fields required beyond core citizen profile
    # Example format:
    # [{"name": "scheme_type", "label": "Scholarship Scheme", "type": "select", "options": ["Merit-cum-Means", "Pre-Matric", "Post-Matric National"], "required": true}]
    form_config = models.JSONField(default=list, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['department', 'name']

    def __str__(self):
        return f"{self.department.name} - {self.name}"
