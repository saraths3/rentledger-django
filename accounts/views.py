import json
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from rentals.models import Property, RentalRequest, User

from .forms import LoginForm, ProfileForm, RegisterForm

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


def _google_enabled():
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


def _google_redirect_uri(request):
    return settings.GOOGLE_REDIRECT_URI or request.build_absolute_uri(
        reverse("google_callback")
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect("property_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome to RentLedger. Your account is ready.")
            if user.role == User.Role.LANDLORD:
                return redirect("dashboard")
            return redirect("property_list")
    else:
        form = RegisterForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form, "google_enabled": _google_enabled()},
    )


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
        {"form": form, "next": next_url, "google_enabled": _google_enabled()},
    )


def google_login(request):
    if request.user.is_authenticated:
        return redirect("property_list")

    if not _google_enabled():
        messages.error(
            request,
            "Google sign-in is not configured. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env.",
        )
        return redirect("login")

    state = secrets.token_urlsafe(32)
    next_url = request.GET.get("next", "")
    request.session["google_oauth_state"] = state
    request.session["google_oauth_next"] = (
        next_url
        if next_url
        and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}
        )
        else ""
    )

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": _google_redirect_uri(request),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return redirect(f"{GOOGLE_AUTH_URL}?{urlencode(params)}")


def google_callback(request):
    expected_state = request.session.pop("google_oauth_state", None)
    next_url = request.session.pop("google_oauth_next", "")

    if request.GET.get("error"):
        messages.error(request, "Google sign-in was cancelled.")
        return redirect("login")

    state = request.GET.get("state", "")
    code = request.GET.get("code", "")

    if not expected_state or not code or not secrets.compare_digest(expected_state, state):
        messages.error(request, "Invalid Google sign-in session. Please try again.")
        return redirect("login")

    token_payload = urlencode(
        {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": _google_redirect_uri(request),
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")

    try:
        token_req = Request(
            GOOGLE_TOKEN_URL,
            data=token_payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(token_req, timeout=10) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))

        access_token = token_data.get("access_token")
        if not access_token:
            raise ValueError("Missing access token")

        info_req = Request(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urlopen(info_req, timeout=10) as resp:
            profile = json.loads(resp.read().decode("utf-8"))
    except (HTTPError, URLError, ValueError, KeyError, json.JSONDecodeError):
        messages.error(request, "Unable to complete Google sign-in. Please try again.")
        return redirect("login")

    email = (profile.get("email") or "").strip().lower()
    if not email or not profile.get("email_verified"):
        messages.error(request, "A verified Google email address is required.")
        return redirect("login")

    full_name = (profile.get("name") or "").strip()[:120]
    user, created = User.objects.get_or_create(
        email=email,
        defaults={"role": User.Role.TENANT, "full_name": full_name},
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    elif full_name and not user.full_name:
        user.full_name = full_name
        user.save(update_fields=["full_name"])

    login(request, user)
    messages.success(request, f"Signed in as {user.email}.")

    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}
    ):
        return redirect(next_url)
    if user.role == User.Role.LANDLORD:
        return redirect("dashboard")
    return redirect("property_list")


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
