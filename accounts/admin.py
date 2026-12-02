from django.contrib import admin
from .models import CitizenProfile, AdminProfile

admin.site.register(CitizenProfile)
admin.site.register(AdminProfile)
