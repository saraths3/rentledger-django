from allauth.socialaccount.providers.google import views as google_views
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from rentals.models import Property, RentalRequest, User

from .forms import LoginForm, ProfileForm, RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect("property_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, "Welcome to RentLedger. Your account is ready.")
            if user.role == User.Role.LANDLORD:
                return redirect("dashboard")
            return redirect("property_list")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("property_list")

    next_url = request.GET.get("next") or request.POST.get("next", "")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Signed in as {user.email}.")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)
            if user.role == User.Role.LANDLORD:
                return redirect("dashboard")
            return redirect("property_list")
    else:
        form = LoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": next_url},
    )


def google_login_view(request):
    if not (settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET):
        messages.error(
            request,
            "Google sign-in is not configured. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env.",
        )
        return redirect("login")
    return google_views.oauth2_login(request)


def google_cancelled_view(request):
    messages.info(request, "Google sign-in was cancelled.")
    return redirect("login")


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("property_list")


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)

    if request.user.role == User.Role.LANDLORD:
        stats = {
            "primary_label": "Active listings",
            "primary_value": Property.objects.filter(landlord=request.user).count(),
            "secondary_label": "Pending requests",
            "secondary_value": RentalRequest.objects.filter(
                property__landlord=request.user,
                status=RentalRequest.Status.PENDING,
            ).count(),
        }
    else:
        stats = {
            "primary_label": "Requests sent",
            "primary_value": RentalRequest.objects.filter(tenant=request.user).count(),
            "secondary_label": "Accepted",
            "secondary_value": RentalRequest.objects.filter(
                tenant=request.user,
                status=RentalRequest.Status.ACCEPTED,
            ).count(),
        }

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "stats": stats,
            "has_password": request.user.has_usable_password(),
        },
    )


@login_required
def change_password_view(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password updated.")
            return redirect("profile")
    else:
        form = PasswordChangeForm(request.user)

    return render(request, "accounts/change_password.html", {"form": form})
