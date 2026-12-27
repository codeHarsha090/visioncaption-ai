"""
Forms for the VisionCaption AI application.

This module defines forms for image upload validation and user feedback.
"""

from django import forms
from django.conf import settings
from PIL import Image, ImageOps


FORMAT_TO_MIME = {
    'JPEG': 'image/jpeg',
    'JPG': 'image/jpeg',
    'MPO': 'image/jpeg',
    'PNG': 'image/png',
    'GIF': 'image/gif',
    'BMP': 'image/bmp',
    'WEBP': 'image/webp',
}


class UploadImageForm(forms.Form):
    """
    Server-side form validation for image uploads.

    Validates file type, size, dimensions, and MIME type before
    triggering the AI inference pipeline.
    """

    IMAGE_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    IMAGE_MIN_WIDTH = 32
    IMAGE_MIN_HEIGHT = 32
    IMAGE_MAX_WIDTH = 8192
    IMAGE_MAX_HEIGHT = 8192

    image = forms.ImageField(
        required=True,
        help_text="Upload an image file (JPG, PNG, GIF, BMP, WebP)"
    )

    def clean_image(self):
        """Validate the uploaded image file."""
        image_file = self.cleaned_data.get('image')

        if not image_file:
            raise forms.ValidationError("No image file provided.")

        # Check file size
        if image_file.size > self.IMAGE_MAX_SIZE:
            max_mb = self.IMAGE_MAX_SIZE / (1024 * 1024)
            raise forms.ValidationError(
                f"File size exceeds maximum allowed size of {max_mb:.0f}MB."
            )

        # Check file extension
        file_name = image_file.name.lower()
        allowed_extensions = settings.ALLOWED_IMAGE_EXTENSIONS
        if not any(file_name.endswith(ext) for ext in allowed_extensions):
            raise forms.ValidationError(
                f"Unsupported file type. Allowed types: {', '.join(allowed_extensions)}"
            )

        # Validate image integrity, MIME type, and dimensions using PIL
        image_file.seek(0)
        try:
            with Image.open(image_file) as img:
                pil_format = (img.format or '').upper()
                mime_type = FORMAT_TO_MIME.get(pil_format)
                if not mime_type and pil_format:
                    mime_type = Image.MIME.get(pil_format)
                if not mime_type:
                    ext = file_name.rsplit('.', 1)[-1]
                    mime_type = 'image/jpeg' if ext in ('jpg', 'jpeg') else f'image/{ext}'

                allowed_mimes = settings.ALLOWED_MIME_TYPES
                if mime_type not in allowed_mimes:
                    raise forms.ValidationError(
                        f"Invalid image format ({mime_type}). Allowed MIME types: {', '.join(allowed_mimes)}"
                    )

                # Account for EXIF rotation when reading dimensions
                oriented = ImageOps.exif_transpose(img)
                width, height = oriented.size

                if width < self.IMAGE_MIN_WIDTH or height < self.IMAGE_MIN_HEIGHT:
                    raise forms.ValidationError(
                        f"Image too small. Minimum dimensions: "
                        f"{self.IMAGE_MIN_WIDTH}x{self.IMAGE_MIN_HEIGHT}"
                    )

                if width > self.IMAGE_MAX_WIDTH or height > self.IMAGE_MAX_HEIGHT:
                    raise forms.ValidationError(
                        f"Image too large. Maximum dimensions: "
                        f"{self.IMAGE_MAX_WIDTH}x{self.IMAGE_MAX_HEIGHT}"
                    )

                self.cleaned_data['width'] = width
                self.cleaned_data['height'] = height
                self.cleaned_data['mime_type'] = mime_type
        except forms.ValidationError:
            raise
        except Exception as e:
            raise forms.ValidationError(f"Invalid image file: {str(e)}")
        finally:
            image_file.seek(0)

        return image_file


class UserFeedbackForm(forms.Form):
    """
    Form for user feedback on analysis results.
    """

    RATING_CHOICES = [
        (1, 'Poor'),
        (2, 'Fair'),
        (3, 'Good'),
        (4, 'Very Good'),
        (5, 'Excellent'),
    ]

    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect,
        required=True,
        help_text="Rate the quality of the analysis"
    )
    comment = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'form-control',
            'placeholder': 'Optional comments about the analysis quality...'
        }),
        required=False,
        help_text="Additional comments (optional)"
    )
    corrected_caption = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 2,
            'class': 'form-control',
            'placeholder': 'Suggest a better caption if the AI caption can be improved...'
        }),
        required=False,
        help_text="Corrected caption (optional)"
    )

    def clean_rating(self):
        """Ensure rating is a valid integer."""
        rating = self.cleaned_data.get('rating')
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise forms.ValidationError("Rating must be between 1 and 5.")
        except (ValueError, TypeError):
            raise forms.ValidationError("Invalid rating value.")
        return rating
