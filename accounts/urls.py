from allauth.socialaccount.providers.google import views as google_views
from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("google/login/", views.google_login_view, name="google_login"),
    path("google/callback/", google_views.oauth2_callback, name="google_callback"),
    path(
        "google/cancelled/",
        views.google_cancelled_view,
        name="socialaccount_login_cancelled",
    ),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("password/", views.change_password_view, name="change_password"),
]
