from django.urls import path

from . import views

urlpatterns = [
    path("", views.property_list, name="property_list"),
    path("properties/new/", views.property_create, name="property_create"),
    path(
        "properties/<int:property_id>/",
        views.property_detail,
        name="property_detail",
    ),
    path(
        "properties/<int:property_id>/edit/",
        views.property_edit,
        name="property_edit",
    ),
    path(
        "properties/<int:property_id>/delete/",
        views.property_delete,
        name="property_delete",
    ),
    path(
        "properties/<int:property_id>/request/",
        views.request_rental,
        name="request_rental",
    ),
    path("my-requests/", views.my_requests, name="my_requests"),
    path(
        "my-requests/<int:request_id>/cancel/",
        views.cancel_request,
        name="cancel_request",
    ),
    path("dashboard/", views.dashboard, name="dashboard"),
    path(
        "requests/<int:request_id>/<str:action>/",
        views.update_request_status,
        name="update_request_status",
    ),
]
