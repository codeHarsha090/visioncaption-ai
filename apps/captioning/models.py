"""
Database models for the VisionCaption AI application.

This module defines all database models for storing image uploads,
AI analysis results, detected objects, OCR text, spatial relationships,
activities, references, and user feedback.
"""

from django.db import models
from django.conf import settings
import uuid


class UploadImage(models.Model):
    """
    Stores uploaded image metadata and file information.
    
    This model tracks all uploaded images, their metadata, and processing status
    in the AI captioning pipeline.
    """
    
    # Status choices for image processing
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    image = models.ImageField(upload_to='uploads/%Y/%m/%d/', blank=False, null=False)
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploads'
    )
    file_size = models.BigIntegerField(help_text="File size in bytes")
    mime_type = models.CharField(max_length=100)
    width = models.IntegerField(help_text="Image width in pixels")
    height = models.IntegerField(help_text="Image height in pixels")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_deleted = models.BooleanField(default=False, help_text="Soft delete flag")
    deleted_at = models.DateTimeField(null=True, blank=True, help_text="When the image was deleted")
    error_message = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Upload Image'
        verbose_name_plural = 'Upload Images'
        indexes = [
            models.Index(fields=['-uploaded_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.original_name} ({self.id})"
    
    @property
    def orientation(self):
        """Return portrait, landscape, or square based on dimensions."""
        if self.width > self.height:
            return 'landscape'
        elif self.height > self.width:
            return 'portrait'
        return 'square'
    
    @property
    def resolution(self):
        """Return resolution string."""
        return f"{self.width}x{self.height}"
    
    @property
    def filename(self):
        """Return the filename for compatibility with templates."""
        return self.original_name


class AnalysisResult(models.Model):
    """
    Stores the complete AI analysis result for an uploaded image.
    
    This includes the generated caption, scene summary, confidence scores,
    OCR text, and processing metadata.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    upload = models.OneToOneField(
        UploadImage,
        on_delete=models.CASCADE,
        related_name='analysis'
    )
    
    # Main captions
    caption = models.TextField(help_text="Generated image caption")
    short_caption = models.CharField(max_length=255, blank=True, help_text="Short caption")
    detailed_caption = models.TextField(blank=True, help_text="Detailed 2-4 sentence caption")
    
    # Scene information
    scene_summary = models.TextField(help_text="Scene context and setting description")
    scene_type = models.CharField(max_length=100, blank=True, help_text="Scene type classification")
    
    # Clarity metrics
    clarity_score = models.FloatField(
        help_text="Image clarity/quality score (0-1)"
    )
    clarity_label = models.CharField(
        max_length=50,
        choices=[
            ('high', 'High Clarity'),
            ('medium', 'Medium Clarity'),
            ('low', 'Low Clarity'),
        ]
    )
    
    # Extended clarity metrics
    resolution = models.CharField(max_length=50, blank=True, help_text="Resolution (e.g., 1920x1080)")
    blur_estimate = models.CharField(max_length=50, blank=True, help_text="Blur level (Low/Medium/High)")
    brightness_level = models.CharField(max_length=50, blank=True, help_text="Brightness level")
    contrast_quality = models.CharField(max_length=50, blank=True, help_text="Contrast quality")
    
    # Reliability
    reliability_note = models.TextField(help_text="Note about prediction reliability")
    confidence_score = models.FloatField(help_text="Overall confidence score (0-1)")
    
    # Extended confidence scores
    caption_confidence = models.FloatField(default=0.5, help_text="Caption generation confidence")
    detection_confidence = models.FloatField(default=0.5, help_text="Object detection confidence")
    ocr_confidence = models.FloatField(default=0.5, help_text="OCR confidence")
    
    # OCR
    ocr_text = models.TextField(blank=True, null=True, help_text="Extracted OCR text")
    
    # Object count
    object_count = models.IntegerField(default=0, help_text="Number of detected objects")
    
    # Warnings
    warnings = models.JSONField(default=list, help_text="Quality warnings")
    
    # Processing
    processing_time = models.FloatField(help_text="Processing time in seconds")
    created_at = models.DateTimeField(auto_now_add=True)
    
    # === NEW: Advanced Analysis Fields ===
    
    # Deep description
    deep_description = models.TextField(
        blank=True, 
        null=True,
        help_text="Comprehensive deep description of the image"
    )
    
    # Theme analysis (stored as JSON)
    theme_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Theme identification and classification results"
    )
    
    # Dimensional analysis (stored as JSON)
    dimensional_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Dimensional measurements and aspect ratio calculations"
    )
    
    # Structural analysis (stored as JSON)
    structural_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structural blueprint and layout representation"
    )
    
    # Metadata analysis (stored as JSON)
    metadata_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Comprehensive metadata and contextual information"
    )
    
    # Complexity analysis (stored as JSON)
    complexity_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Effort estimation and complexity metrics"
    )
    
    # Supplementary analysis (stored as JSON)
    supplementary_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Supplementary details and secondary attributes"
    )
    
    # Color analysis (stored as JSON - for backward compatibility)
    color_analysis = models.JSONField(
        default=dict,
        blank=True,
        help_text="Color palette extraction and analysis"
    )
    
    # Color harmony
    color_harmony = models.CharField(
        max_length=50,
        blank=True,
        help_text="Color harmony type (Monochromatic, Complementary, etc.)"
    )
    
    # Color temperature
    color_temperature = models.CharField(
        max_length=20,
        blank=True,
        help_text="Color temperature (Warm, Cool, Neutral)"
    )
    
    # Primary theme
    primary_theme = models.CharField(
        max_length=50,
        blank=True,
        help_text="Primary detected theme"
    )
    
    # Mood/style
    mood = models.CharField(
        max_length=50,
        blank=True,
        help_text="Inferred mood of the image"
    )
    
    # Visual style
    visual_style = models.CharField(
        max_length=50,
        blank=True,
        help_text="Visual style classification"
    )
    
    # Complexity score
    complexity_score = models.FloatField(
        default=0.5,
        help_text="Overall complexity score (0-1)"
    )
    
    # Estimated processing time
    estimated_time = models.CharField(
        max_length=50,
        blank=True,
        help_text="Estimated processing time"
    )
    
    # Orientation
    orientation = models.CharField(
        max_length=20,
        blank=True,
        help_text="Image orientation (Landscape, Portrait, Square)"
    )
    
    # Aspect ratio category
    aspect_ratio = models.CharField(
        max_length=10,
        blank=True,
        help_text="Aspect ratio category (e.g., 16:9, 4:3)"
    )
    
    # Resolution category
    resolution_category = models.CharField(
        max_length=20,
        blank=True,
        help_text="Resolution category (4K, Full HD, HD, SD)"
    )
    
    # Megapixel count
    megapixels = models.FloatField(
        default=0.0,
        help_text="Image megapixel count"
    )
    
    # Vibrancy score
    vibrancy_score = models.FloatField(
        default=0.0,
        help_text="Color vibrancy score (0-100)"
    )
    
    # Print size
    print_size_300dpi = models.CharField(
        max_length=50,
        blank=True,
        help_text="Estimated print size at 300 DPI"
    )
    
    # Depth analysis
    depth_type = models.CharField(
        max_length=50,
        blank=True,
        help_text="Depth type (Natural Perspective, Uniform Focus, etc.)"
    )
    
    # Composition type
    composition_type = models.CharField(
        max_length=30,
        blank=True,
        help_text="Composition type (Minimalist, Open, Filled, Dense)"
    )
    
    # Visual balance
    visual_balance = models.CharField(
        max_length=30,
        blank=True,
        help_text="Visual balance type (Symmetrical, Dynamic, etc.)"
    )
    
    # Rule of thirds score
    thirds_alignment_score = models.IntegerField(
        default=0,
        help_text="Rule of thirds alignment score (0-100)"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Analysis Result'
        verbose_name_plural = 'Analysis Results'
    
    def __str__(self):
        return f"Analysis {self.id} - {self.caption[:50]}..."


class DetectedObject(models.Model):
    """
    Stores detected objects from the image with confidence scores
    and bounding box coordinates.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='detected_objects'
    )
    label = models.CharField(max_length=100, help_text="Object class label")
    confidence = models.FloatField(help_text="Confidence score (0-1)")
    bbox_x = models.FloatField(help_text="Bounding box x coordinate")
    bbox_y = models.FloatField(help_text="Bounding box y coordinate")
    bbox_w = models.FloatField(help_text="Bounding box width")
    bbox_h = models.FloatField(help_text="Bounding box height")
    quantity = models.IntegerField(default=1, help_text="Number of instances")
    
    class Meta:
        ordering = ['-confidence']
        verbose_name = 'Detected Object'
        verbose_name_plural = 'Detected Objects'
    
    def __str__(self):
        return f"{self.label} ({self.confidence:.2f})"
    
    @property
    def name(self):
        """Return the name for compatibility with templates."""
        return self.label


class SpatialRelation(models.Model):
    """
    Stores spatial relationships between detected objects.
    Examples: 'person beside table', 'cup on table', 'car near building'.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='spatial_relations'
    )
    subject = models.CharField(max_length=100, help_text="Subject object")
    relation = models.CharField(
        max_length=50,
        choices=[
            ('on', 'On'),
            ('beside', 'Beside'),
            ('near', 'Near'),
            ('behind', 'Behind'),
            ('in front of', 'In Front Of'),
            ('above', 'Above'),
            ('below', 'Below'),
            ('inside', 'Inside'),
            ('holding', 'Holding'),
            ('riding', 'Riding'),
            ('walking', 'Walking'),
        ]
    )
    object_name = models.CharField(max_length=100, help_text="Related object")
    confidence = models.FloatField(help_text="Confidence score (0-1)")
    
    class Meta:
        verbose_name = 'Spatial Relation'
        verbose_name_plural = 'Spatial Relations'
    
    def __str__(self):
        return f"{self.subject} {self.relation} {self.object_name}"


class ActivityTag(models.Model):
    """
    Stores inferred activities from the image.
    Examples: 'walking', 'cooking', 'cycling', 'typing', 'driving'.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='activities'
    )
    activity_name = models.CharField(max_length=100, help_text="Activity name")
    confidence = models.FloatField(help_text="Confidence score (0-1)")
    rationale = models.TextField(help_text="Explanation for activity inference")
    
    class Meta:
        verbose_name = 'Activity Tag'
        verbose_name_plural = 'Activity Tags'
    
    def __str__(self):
        return f"{self.activity_name} ({self.confidence:.2f})"
    
    @property
    def name(self):
        """Return the name for compatibility with templates."""
        return self.activity_name


class ReferenceLink(models.Model):
    """
    Stores reference links and citations for models, datasets,
    and documentation used in the analysis.
    """
    
    SOURCE_CHOICES = [
        ('model', 'AI Model'),
        ('dataset', 'Dataset'),
        ('documentation', 'Documentation'),
        ('paper', 'Research Paper'),
        ('library', 'Library/Tool'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='references'
    )
    title = models.CharField(max_length=255, help_text="Reference title")
    url = models.URLField(help_text="Reference URL")
    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    citation_note = models.TextField(blank=True, help_text="Citation notes")
    
    class Meta:
        verbose_name = 'Reference Link'
        verbose_name_plural = 'Reference Links'
    
    def __str__(self):
        return f"{self.title} ({self.source_type})"


class UserFeedback(models.Model):
    """
    Stores user feedback on analysis results for future model improvement.
    Allows users to rate quality and provide corrected captions.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='feedback'
    )
    rating = models.IntegerField(
        choices=[
            (1, 'Poor'),
            (2, 'Fair'),
            (3, 'Good'),
            (4, 'Very Good'),
            (5, 'Excellent'),
        ],
        help_text="User rating (1-5)"
    )
    comment = models.TextField(blank=True, help_text="User comment")
    corrected_caption = models.TextField(blank=True, help_text="User-provided correction")
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'User Feedback'
        verbose_name_plural = 'User Feedback'
    
    def __str__(self):
        return f"Feedback {self.rating} stars - {self.analysis.id}"


class ColorPaletteEntry(models.Model):
    """
    Stores dominant colors extracted from the image with percentage coverage
    and human-readable color names.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='color_palette'
    )
    hex_code = models.CharField(max_length=7, help_text="Hex color code (e.g., #FF5733)")
    rgb_red = models.IntegerField(help_text="Red component (0-255)")
    rgb_green = models.IntegerField(help_text="Green component (0-255)")
    rgb_blue = models.IntegerField(help_text="Blue component (0-255)")
    color_name = models.CharField(max_length=100, help_text="Human-readable color name")
    percentage = models.FloatField(help_text="Percentage of image coverage (0-100)")
    hsl_hue = models.FloatField(default=0, help_text="Hue value (0-360)")
    hsl_saturation = models.FloatField(default=0, help_text="Saturation value (0-100)")
    hsl_lightness = models.FloatField(default=0, help_text="Lightness value (0-100)")
    
    class Meta:
        ordering = ['-percentage']
        verbose_name = 'Color Palette Entry'
        verbose_name_plural = 'Color Palette Entries'
    
    def __str__(self):
        return f"{self.color_name} ({self.hex_code}) - {self.percentage:.1f}%"


class LayoutZone(models.Model):
    """
    Stores blueprint-style image breakdown with spatial zone analysis.
    Maps image regions to foreground, midground, background, and position zones.
    """
    
    ZONE_TYPE_CHOICES = [
        ('foreground', 'Foreground'),
        ('midground', 'Midground'),
        ('background', 'Background'),
        ('left_zone', 'Left Zone'),
        ('center_zone', 'Center Zone'),
        ('right_zone', 'Right Zone'),
        ('top_zone', 'Top Zone'),
        ('bottom_zone', 'Bottom Zone'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name='layout_zones'
    )
    zone_type = models.CharField(max_length=20, choices=ZONE_TYPE_CHOICES)
    zone_label = models.CharField(max_length=100, help_text="Zone label (e.g., 'Primary Focus', 'Supporting Elements')")
    description = models.TextField(help_text="Description of content in this zone")
    dominant_objects = models.JSONField(default=list, help_text="List of dominant objects in this zone")
    confidence = models.FloatField(help_text="Confidence score for zone classification (0-1)")
    edge_density = models.FloatField(
        default=0.0,
        help_text="Edge density in this zone (0-100)"
    )
    
    class Meta:
        ordering = ['zone_type']
        verbose_name = 'Layout Zone'
        verbose_name_plural = 'Layout Zones'
    
    def __str__(self):
        return f"{self.zone_type} - {self.zone_label}"