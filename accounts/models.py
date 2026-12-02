from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class CitizenProfile(models.Model):
    ROLE_CHOICES = [
        ('CITIZEN', 'Citizen'),
        ('ADMIN', 'Administrator'),
        ('SUPERADMIN', 'SuperAdmin'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    CATEGORY_CHOICES = [
        ('General', 'General'),
        ('OBC', 'Other Backward Class (OBC)'),
        ('SC', 'Scheduled Caste (SC)'),
        ('ST', 'Scheduled Tribe (ST)'),
        ('EWS', 'Economically Weaker Section (EWS)'),
    ]

    EDUCATION_CHOICES = [
        ('10th', 'Secondary (10th Class)'),
        ('12th', 'Senior Secondary (12th Class)'),
        ('Diploma', 'Diploma / Polytechnic'),
        ('Undergraduate', 'Undergraduate (B.Tech / B.Sc / B.A / B.Com)'),
        ('Postgraduate', 'Postgraduate (M.Tech / M.Sc / M.A / MBA / Ph.D)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='citizen_profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='CITIZEN')
    full_name = models.CharField(max_length=150, blank=True)
    aadhaar_number = models.CharField(max_length=12, blank=True, help_text="12-digit simulated Aadhaar Number")
    phone_number = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True)
    father_or_spouse_name = models.CharField(max_length=150, blank=True)
    address_line = models.TextField(blank=True, help_text="Permanent residential address")
    district = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, default='National Capital Territory of Delhi')
    pincode = models.CharField(max_length=10, blank=True)
    annual_income = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text="Annual Family Income in INR")
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='General')
    education_level = models.CharField(max_length=100, choices=EDUCATION_CHOICES, blank=True)
    occupation = models.CharField(max_length=100, blank=True)
    institution_or_employer = models.CharField(max_length=200, blank=True)
    digilocker_linked = models.BooleanField(default=True, help_text="Interoperable DigiLocker status")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    @property
    def is_superadmin(self):
        return self.role == 'SUPERADMIN'

    @property
    def is_admin(self):
        if self.is_superadmin or self.user.is_superuser:
            return True
        if self.role == 'ADMIN':
            admin_profile = getattr(self.user, 'admin_profile', None)
            if admin_profile is not None:
                return admin_profile.verification_status == 'VERIFIED'
            return True
        return self.user.is_staff

    @property
    def masked_aadhaar(self):
        if self.aadhaar_number and len(self.aadhaar_number) >= 4:
            return f"XXXX-XXXX-{self.aadhaar_number[-4:]}"
        return "XXXX-XXXX-0000"

    @property
    def display_name(self):
        if self.full_name:
            return self.full_name
        return self.user.get_full_name() or self.user.username

    @property
    def profile_completion(self):
        fields = [
            self.full_name,
            self.aadhaar_number,
            self.phone_number,
            self.date_of_birth,
            self.gender,
            self.address_line,
            self.district,
            self.pincode,
            self.category,
            self.education_level,
        ]
        completed = sum(1 for f in fields if f)
        return int((completed / len(fields)) * 100)

    @property
    def is_complete(self):
        return self.profile_completion >= 80


class AdminProfile(models.Model):
    VERIFICATION_STATUS_CHOICES = [
        ('PENDING', 'Pending Verification'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile')
    full_name = models.CharField(max_length=150)
    official_email = models.EmailField()
    phone_number = models.CharField(max_length=15)
    employee_id = models.CharField(max_length=60, unique=True, help_text="Government Employee / Dept ID")
    department_name = models.CharField(max_length=150)
    designation = models.CharField(max_length=150)
    id_card_photo = models.FileField(upload_to='admin_id_cards/')
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS_CHOICES,
        default='PENDING'
    )
    verification_remarks = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_admins'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.employee_id}) - {self.get_verification_status_display()}"

    @property
    def is_verified(self):
        return self.verification_status == 'VERIFIED'


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        role = 'ADMIN' if instance.is_superuser or instance.is_staff else 'CITIZEN'
        CitizenProfile.objects.create(
            user=instance,
            role=role,
            full_name=instance.get_full_name() or instance.username
        )
    else:
        if hasattr(instance, 'citizen_profile'):
            instance.citizen_profile.save()
