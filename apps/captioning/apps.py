"""
Captioning app configuration.
"""

from django.apps import AppConfig


class CaptioningConfig(AppConfig):
    """Configuration for the captioning app."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.captioning'
    verbose_name = 'Image Captioning'
    description = 'Automated image captioning, scene understanding, and explainable AI analysis'