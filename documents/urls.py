from django.urls import path
from . import views

urlpatterns = [
    path('documents/', views.document_list_view, name='document_list'),
    path('documents/upload/', views.document_upload_view, name='document_upload'),
    path('documents/<int:doc_id>/download/', views.document_download_view, name='document_download'),
    path('documents/<int:doc_id>/delete/', views.document_delete_view, name='document_delete'),
]
