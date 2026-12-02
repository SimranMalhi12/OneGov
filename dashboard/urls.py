from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('citizen/dashboard/', views.citizen_dashboard_view, name='citizen_dashboard'),
    path('admin-portal/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-portal/interop-monitor/', views.interop_monitor_view, name='interop_monitor'),
    path('superadmin-portal/dashboard/', views.superadmin_dashboard_view, name='superadmin_dashboard'),
    path('superadmin-portal/admins/<int:admin_id>/verify/', views.superadmin_verify_admin_view, name='superadmin_verify_admin'),
    path('superadmin-portal/admins/<int:admin_id>/delete/', views.superadmin_delete_admin_view, name='superadmin_delete_admin'),
    path('superadmin-portal/admins/<int:admin_id>/id-card/', views.superadmin_view_id_card, name='superadmin_view_id_card'),
]
