# Generated migration for advanced analysis fields

from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('captioning', '0004_uploadimage_deleted_at_uploadimage_is_deleted'),
    ]

    operations = [
        # Add new fields to AnalysisResult model
        migrations.AddField(
            model_name='analysisresult',
            name='deep_description',
            field=models.TextField(blank=True, help_text='Comprehensive deep description of the image', null=True),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='theme_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Theme identification and classification results'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='dimensional_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Dimensional measurements and aspect ratio calculations'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='structural_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Structural blueprint and layout representation'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='metadata_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Comprehensive metadata and contextual information'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='complexity_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Effort estimation and complexity metrics'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='supplementary_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Supplementary details and secondary attributes'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='color_analysis',
            field=models.JSONField(blank=True, default=dict, help_text='Color palette extraction and analysis'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='color_harmony',
            field=models.CharField(blank=True, help_text='Color harmony type (Monochromatic, Complementary, etc.)', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='color_temperature',
            field=models.CharField(blank=True, help_text='Color temperature (Warm, Cool, Neutral)', max_length=20),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='primary_theme',
            field=models.CharField(blank=True, help_text='Primary detected theme', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='mood',
            field=models.CharField(blank=True, help_text='Inferred mood of the image', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='visual_style',
            field=models.CharField(blank=True, help_text='Visual style classification', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='complexity_score',
            field=models.FloatField(default=0.5, help_text='Overall complexity score (0-1)'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='estimated_time',
            field=models.CharField(blank=True, help_text='Estimated processing time', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='orientation',
            field=models.CharField(blank=True, help_text='Image orientation (Landscape, Portrait, Square)', max_length=20),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='aspect_ratio',
            field=models.CharField(blank=True, help_text='Aspect ratio category (e.g., 16:9, 4:3)', max_length=10),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='resolution_category',
            field=models.CharField(blank=True, help_text='Resolution category (4K, Full HD, HD, SD)', max_length=20),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='megapixels',
            field=models.FloatField(default=0.0, help_text='Image megapixel count'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='vibrancy_score',
            field=models.FloatField(default=0.0, help_text='Color vibrancy score (0-100)'),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='print_size_300dpi',
            field=models.CharField(blank=True, help_text='Estimated print size at 300 DPI', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='depth_type',
            field=models.CharField(blank=True, help_text='Depth type (Natural Perspective, Uniform Focus, etc.)', max_length=50),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='composition_type',
            field=models.CharField(blank=True, help_text='Composition type (Minimalist, Open, Filled, Dense)', max_length=30),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='visual_balance',
            field=models.CharField(blank=True, help_text='Visual balance type (Symmetrical, Dynamic, etc.)', max_length=30),
        ),
        migrations.AddField(
            model_name='analysisresult',
            name='thirds_alignment_score',
            field=models.IntegerField(default=0, help_text='Rule of thirds alignment score (0-100)'),
        ),
        # Add HSL fields to ColorPaletteEntry model
        migrations.AddField(
            model_name='colorpaletteentry',
            name='hsl_hue',
            field=models.FloatField(default=0, help_text='Hue value (0-360)'),
        ),
        migrations.AddField(
            model_name='colorpaletteentry',
            name='hsl_saturation',
            field=models.FloatField(default=0, help_text='Saturation value (0-100)'),
        ),
        migrations.AddField(
            model_name='colorpaletteentry',
            name='hsl_lightness',
            field=models.FloatField(default=0, help_text='Lightness value (0-100)'),
        ),
        # Add edge density to LayoutZone model
        migrations.AddField(
            model_name='layoutzone',
            name='edge_density',
            field=models.FloatField(default=0.0, help_text='Edge density in this zone (0-100)'),
        ),
    ]