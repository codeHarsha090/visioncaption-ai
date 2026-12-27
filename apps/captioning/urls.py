"""
URL configuration for the captioning app.
"""

from django.urls import path
from . import views

app_name = 'captioning'

urlpatterns = [
    # Main pages
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_view, name='upload'),
    path('result/<uuid:id>/', views.result_view, name='result'),
    path('history/', views.history_view, name='history'),
    path('references/<uuid:id>/', views.references_view, name='references'),

    # API endpoints
    path('api/analyze/<uuid:id>/', views.api_analyze, name='api_analyze'),
    path('api/status/<uuid:id>/', views.analysis_status, name='analysis_status'),
    path('api/feedback/<uuid:id>/', views.api_feedback, name='api_feedback'),
    path('api/reanalyze/<uuid:id>/', views.reanalyze_upload, name='reanalyze'),

    # Export endpoints
    path('export/<uuid:id>/json/', views.export_json, name='export_json'),
    path('export/<uuid:id>/pdf/', views.export_pdf, name='export_pdf'),

    # AJAX endpoints
    path('ajax/upload/', views.ajax_upload, name='ajax_upload'),

    # Delete/Restore endpoints
    path('delete/<uuid:id>/', views.delete_upload, name='delete_upload'),
    path('restore/<uuid:id>/', views.restore_upload, name='restore_upload'),

    # PWA & Hosting endpoints
    path('sw.js', views.service_worker, name='service_worker'),
    path('offline/', views.offline_view, name='offline'),
    path('health/', views.health_check, name='health_check'),
]
