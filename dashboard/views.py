from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

# Create your views here.
def home(request):
    if request.user.is_authenticated:
        if request.user.role == 'client':
            return redirect('client_dashboard')
        elif request.user.role == 'freelancer':
            return redirect('freelancer_dashboard')
        else:
            # Fallback for admin users without role
            return redirect('client_dashboard')
    return render(request, "home.html")


@login_required
def client_dashboard(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        return redirect('freelancer_dashboard')
    return render(request, "dashboard/client_dashboard.html")


@login_required
def freelancer_dashboard(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return redirect('client_dashboard')
    return render(request, "dashboard/freelancer_dashboard.html")


def privacy_policy(request):
    return render(request, "privacy_policy.html")


def terms_and_services(request):
    return render(request, "terms_and_services.html")