from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('admin-portal/register/', views.admin_register_view, name='admin_register'),
    path('admin-portal/login/', views.admin_login_view, name='admin_login'),
    path('superadmin-portal/login/', views.superadmin_login_view, name='superadmin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('dashboard/', views.dashboard_router, name='dashboard_router'),
]
