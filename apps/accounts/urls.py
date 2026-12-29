"""
URL configuration for accounts app.
Sign in / sign up disabled — redirect any old account URLs cleanly to the dashboard.
"""
from django.urls import path
from django.views.generic import RedirectView

app_name = 'accounts'

urlpatterns = [
    path('signup/', RedirectView.as_view(url='/', permanent=False), name='signup'),
    path('login/', RedirectView.as_view(url='/', permanent=False), name='login'),
    path('logout/', RedirectView.as_view(url='/', permanent=False), name='logout'),
    path('profile/', RedirectView.as_view(url='/', permanent=False), name='profile'),
]
