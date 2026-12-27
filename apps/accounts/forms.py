"""
Authentication forms for VisionCaption AI.
"""

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """User registration form with unique email validation."""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'you@example.com',
            'autocomplete': 'email',
        }),
    )

    class Meta:
        model = User
        fields = ('username', 'email')
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username',
                'autocomplete': 'username',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Create a strong password',
            'autocomplete': 'new-password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password',
        })

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class LoginForm(forms.Form):
    """Login form accepting either username or email."""

    identifier = forms.CharField(
        label='Username or Email',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or email',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        }),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        identifier = (cleaned.get('identifier') or '').strip()
        password = cleaned.get('password') or ''

        if not identifier or not password:
            return cleaned

        username = identifier
        if '@' in identifier:
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched:
                username = matched.username

        user = authenticate(self.request, username=username, password=password)
        if user is None:
            raise forms.ValidationError('Invalid username/email or password.')
        if not user.is_active:
            raise forms.ValidationError('This account is disabled.')
        self.user = user
        return cleaned


class ProfileForm(forms.ModelForm):
    """Allow users to update their avatar image, email, and bio."""

    MAX_AVATAR_BYTES = 5 * 1024 * 1024  # 5 MB
    ALLOWED_AVATAR_EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')

    remove_avatar = forms.BooleanField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = User
        fields = ('avatar', 'email', 'bio')
        widgets = {
            'avatar': forms.ClearableFileInput(attrs={
                'class': 'd-none',
                'accept': 'image/*',
                'id': 'avatar-file-input',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'you@example.com',
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Tell us a bit about yourself (optional)...',
            }),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if not avatar:
            return avatar
        if hasattr(avatar, 'size') and avatar.size > self.MAX_AVATAR_BYTES:
            raise forms.ValidationError('Profile photo must be 5 MB or smaller.')
        name = getattr(avatar, 'name', '').lower()
        if name and not name.endswith(self.ALLOWED_AVATAR_EXTS):
            raise forms.ValidationError('Please upload a JPG, PNG, WebP, or GIF image.')
        return avatar

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if email and qs.exists():
            raise forms.ValidationError('That email is already used by another account.')
        return email
