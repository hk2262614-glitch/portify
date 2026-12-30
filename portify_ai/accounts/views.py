from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import AccountSettingsForm, LoginForm, RegistrationForm
from .models import UserProfile


def _safe_next_url(request, fallback='portfolios:dashboard'):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return next_url
    return fallback


def register_view(request):
    if request.user.is_authenticated:
        return redirect('portfolios:dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Welcome to Portify AI! Start by answering a few quick questions.')
            return redirect('portfolios:dashboard')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('portfolios:dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect(_safe_next_url(request))
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {'form': form, 'next': request.GET.get('next', '')})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('landing')


@login_required
def settings_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = AccountSettingsForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account settings updated.')
            return redirect('accounts:settings')
    else:
        form = AccountSettingsForm(instance=request.user)

    return render(request, 'accounts/settings.html', {
        'form': form,
        'profile': profile,
        'portfolio_count': request.user.portfolios.count(),
        'payment_gateway_enabled': settings.PAYMENT_GATEWAY_ENABLED,
        'payment_provider': settings.PAYMENT_PROVIDER,
    })
