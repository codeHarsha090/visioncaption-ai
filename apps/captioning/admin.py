"""
Django Admin configuration for captioning app.
"""
from django.contrib import admin
from .models import (
    UploadImage,
    AnalysisResult,
    DetectedObject,
    SpatialRelation,
    ActivityTag,
    ReferenceLink,
    UserFeedback,
    ColorPaletteEntry,
    LayoutZone
)


@admin.register(UploadImage)
class UploadImageAdmin(admin.ModelAdmin):
    """Admin interface for UploadImage model."""
    list_display = ['id', 'original_name', 'status', 'uploaded_at', 'width', 'height']
    list_filter = ['status', 'uploaded_at']
    search_fields = ['original_name', 'id']
    readonly_fields = ['id', 'uploaded_at']
    ordering = ['-uploaded_at']


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    """Admin interface for AnalysisResult model."""
    list_display = ['id', 'upload', 'caption', 'confidence_score', 'created_at']
    list_filter = ['clarity_label', 'created_at']
    search_fields = ['caption', 'scene_summary']
    readonly_fields = ['id', 'created_at']
    ordering = ['-created_at']


@admin.register(DetectedObject)
class DetectedObjectAdmin(admin.ModelAdmin):
    """Admin interface for DetectedObject model."""
    list_display = ['label', 'analysis', 'confidence', 'quantity']
    list_filter = ['label']
    search_fields = ['label']
    ordering = ['-confidence']


@admin.register(SpatialRelation)
class SpatialRelationAdmin(admin.ModelAdmin):
    """Admin interface for SpatialRelation model."""
    list_display = ['subject', 'relation', 'object_name', 'analysis', 'confidence']
    list_filter = ['relation']
    search_fields = ['subject', 'object_name']
    ordering = ['-confidence']


@admin.register(ActivityTag)
class ActivityTagAdmin(admin.ModelAdmin):
    """Admin interface for ActivityTag model."""
    list_display = ['activity_name', 'analysis', 'confidence']
    list_filter = ['activity_name']
    search_fields = ['activity_name']
    ordering = ['-confidence']


@admin.register(ReferenceLink)
class ReferenceLinkAdmin(admin.ModelAdmin):
    """Admin interface for ReferenceLink model."""
    list_display = ['title', 'source_type', 'analysis']
    list_filter = ['source_type']
    search_fields = ['title', 'url']


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    """Admin interface for UserFeedback model."""
    list_display = ['rating', 'analysis', 'submitted_at']
    list_filter = ['rating', 'submitted_at']
    search_fields = ['comment']
    readonly_fields = ['id', 'submitted_at']
    ordering = ['-submitted_at']


@admin.register(ColorPaletteEntry)
class ColorPaletteEntryAdmin(admin.ModelAdmin):
    """Admin interface for ColorPaletteEntry model."""
    list_display = ['color_name', 'hex_code', 'percentage', 'analysis']
    list_filter = ['color_name']
    search_fields = ['color_name', 'hex_code']
    ordering = ['-percentage']


@admin.register(LayoutZone)
class LayoutZoneAdmin(admin.ModelAdmin):
    """Admin interface for LayoutZone model."""
    list_display = ['zone_type', 'zone_label', 'confidence', 'analysis']
    list_filter = ['zone_type']
    search_fields = ['zone_label', 'description']
    ordering = ['zone_type']