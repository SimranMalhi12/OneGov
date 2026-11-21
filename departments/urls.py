from django.urls import path
from . import views

urlpatterns = [
    path('services/', views.services_list_view, name='services_list'),
    path('services/<str:service_code>/', views.service_detail_view, name='service_detail'),
    path('departments/<str:dept_code>/', views.department_detail_view, name='department_detail'),
]
