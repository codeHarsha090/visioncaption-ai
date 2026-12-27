"""
Authentication and profile views for VisionCaption AI.
"""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from apps.captioning.models import UploadImage
from .forms import LoginForm, ProfileForm, SignUpForm


def _safe_next_url(request, default='captioning:dashboard'):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return default


def signup_view(request):
    """Register a new account and sign in immediately."""
    if request.user.is_authenticated:
        return redirect('captioning:dashboard')

    next_url = request.GET.get('next', '')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to VisionCaption AI, {user.username}! Your account is ready.")
            return redirect(_safe_next_url(request, 'captioning:upload'))
    else:
        form = SignUpForm()

    return render(request, 'accounts/signup.html', {'form': form, 'next': next_url})


def login_view(request):
    """Sign in using username or email."""
    if request.user.is_authenticated:
        return redirect('captioning:dashboard')

    next_url = request.GET.get('next', '')
    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid() and form.user is not None:
            login(request, form.user)
            messages.success(request, f"Welcome back, {form.user.username}!")
            return redirect(_safe_next_url(request, 'captioning:dashboard'))
    else:
        form = LoginForm(request=request)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@require_http_methods(["POST"])
def logout_view(request):
    """Sign out cleanly via POST."""
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect('captioning:dashboard')


@login_required
def profile_view(request):
    """View and edit user profile (with avatar upload) + personal analysis stats."""
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            if form.cleaned_data.get('remove_avatar') and user.avatar:
                user.avatar.delete(save=False)
                user.avatar = None
            user.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    user_uploads = UploadImage.objects.filter(uploaded_by=request.user, is_deleted=False)
    stats = {
        'total_uploads': user_uploads.count(),
        'completed': user_uploads.filter(status='completed').count(),
        'failed': user_uploads.filter(status='failed').count(),
    }
    return render(request, 'accounts/profile.html', {'form': form, 'stats': stats})
