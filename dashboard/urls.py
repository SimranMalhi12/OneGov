from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('citizen/dashboard/', views.citizen_dashboard_view, name='citizen_dashboard'),
    path('admin-portal/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-portal/interop-monitor/', views.interop_monitor_view, name='interop_monitor'),
]
