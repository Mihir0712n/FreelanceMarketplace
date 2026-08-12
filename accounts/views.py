from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from .forms import UserRegistrationForm


def register(request):
    """
    Register a new Client or Freelancer.
    """
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Registration successful! Please login to continue."
            )

            return redirect("login")

        else:
            messages.error(
                request,
                "Please correct the errors below."
            )

    else:
        form = UserRegistrationForm()

    context = {
        "form": form
    }

    return render(request, "accounts/register.html", context)


def login_view(request):
    """
    Log in an existing user.
    """
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect('home')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    """
    Log out the current user.
    """
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')


from django.http import JsonResponse

def set_role_session(request):
    """
    Save the selected signup role in the session for Google OAuth auto signup.
    """
    role = request.GET.get('role', 'client')
    if role in ['client', 'freelancer']:
        request.session['social_signup_role'] = role
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error', 'message': 'Invalid role'}, status=400)