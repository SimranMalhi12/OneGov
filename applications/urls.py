from django.urls import path
from . import views

urlpatterns = [
    path('services/<str:service_code>/apply/', views.apply_service_view, name='apply_service'),
    path('my-applications/', views.my_applications_view, name='my_applications'),
    path('applications/<str:application_id>/', views.application_detail_view, name='application_detail'),
    path('applications/<str:application_id>/review/', views.admin_review_application_view, name='admin_review_application'),
    path('track/', views.track_application_view, name='track_application'),
    path('track/<str:application_id>/', views.track_application_view, name='track_application_with_id'),
]
