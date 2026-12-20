from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import PropertyForm
from .models import Property, RentalRequest, User


def property_list(request):
    location = request.GET.get("location", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    beds = request.GET.get("beds", "").strip()
    properties = Property.objects.select_related("landlord")

    if location:
        properties = properties.filter(location__icontains=location)

    if max_price:
        try:
            price_limit = Decimal(max_price)
            if price_limit < 0:
                messages.error(request, "Max price must be zero or greater.")
            else:
                properties = properties.filter(price__lte=price_limit)
        except InvalidOperation:
            messages.error(request, "Enter a valid number for max price.")

    if beds.isdigit():
        properties = properties.filter(bedrooms__gte=int(beds))

    is_tenant = (
        request.user.is_authenticated and request.user.role == User.Role.TENANT
    )
    property_items = list(properties)
    cities = sorted(
        {
            loc.split(",")[0].strip()
            for loc in Property.objects.values_list("location", flat=True)
            if loc.strip()
        }
    )

    if is_tenant:
        requested = dict(
            RentalRequest.objects.filter(tenant=request.user).values_list(
                "property_id", "status"
            )
        )
        for prop in property_items:
            prop.user_request_status = requested.get(prop.id)

    return render(
        request,
        "rentals/property_list.html",
        {
            "properties": property_items,
            "result_count": len(property_items),
            "location": location,
            "max_price": max_price,
            "beds": beds,
            "cities": cities,
            "is_tenant": is_tenant,
        },
    )


def property_detail(request, property_id):
    prop = get_object_or_404(
        Property.objects.select_related("landlord").annotate(
            request_count=Count("rental_requests")
        ),
        pk=property_id,
    )
    is_tenant = (
        request.user.is_authenticated and request.user.role == User.Role.TENANT
    )
    is_owner = (
        request.user.is_authenticated and prop.landlord_id == request.user.id
    )
    user_request = None
    if is_tenant:
        user_request = RentalRequest.objects.filter(
            tenant=request.user,
            property=prop,
        ).first()

    return render(
        request,
        "rentals/property_detail.html",
        {
            "prop": prop,
            "is_tenant": is_tenant,
            "is_owner": is_owner,
            "user_request": user_request,
        },
    )


@login_required
def property_create(request):
    if request.user.role != User.Role.LANDLORD:
        return HttpResponseForbidden("Only landlords can add properties.")

    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            prop = form.save(commit=False)
            prop.landlord = request.user
            prop.save()
            messages.success(request, f"Published \"{prop.title}\".")
            return redirect("dashboard")
    else:
        form = PropertyForm()

    return render(
        request,
        "rentals/property_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def property_edit(request, property_id):
    if request.user.role != User.Role.LANDLORD:
        return HttpResponseForbidden("Only landlords can edit properties.")

    prop = get_object_or_404(Property, pk=property_id)
    if prop.landlord_id != request.user.id:
        return HttpResponseForbidden("You do not own this property.")

    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES, instance=prop)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated \"{prop.title}\".")
            return redirect("dashboard")
    else:
        form = PropertyForm(instance=prop)

    return render(
        request,
        "rentals/property_form.html",
        {"form": form, "is_edit": True, "prop": prop},
    )


@login_required
@require_POST
def property_delete(request, property_id):
    if request.user.role != User.Role.LANDLORD:
        return HttpResponseForbidden("Only landlords can delete properties.")

    prop = get_object_or_404(Property, pk=property_id)
    if prop.landlord_id != request.user.id:
        return HttpResponseForbidden("You do not own this property.")

    title = prop.title
    prop.delete()
    messages.success(request, f"Removed \"{title}\".")
    return redirect("dashboard")


@login_required
@require_POST
def request_rental(request, property_id):
    if request.user.role != User.Role.TENANT:
        return HttpResponseForbidden("Only tenants can request rentals.")

    prop = get_object_or_404(Property, pk=property_id)
    _, created = RentalRequest.objects.get_or_create(
        tenant=request.user,
        property=prop,
    )
    if created:
        messages.success(request, f"Rental request sent for {prop.title}.")
    else:
        messages.info(request, f"You already requested {prop.title}.")

    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}
    ):
        return redirect(next_url)
    return redirect("property_list")


@login_required
def my_requests(request):
    if request.user.role != User.Role.TENANT:
        return HttpResponseForbidden("Only tenants can view their requests.")

    rental_requests = RentalRequest.objects.filter(
        tenant=request.user
    ).select_related("property", "property__landlord")

    status_counts = {
        "total": rental_requests.count(),
        "pending": rental_requests.filter(
            status=RentalRequest.Status.PENDING
        ).count(),
        "accepted": rental_requests.filter(
            status=RentalRequest.Status.ACCEPTED
        ).count(),
    }

    return render(
        request,
        "rentals/my_requests.html",
        {
            "rental_requests": rental_requests,
            "stats": status_counts,
        },
    )


@login_required
@require_POST
def cancel_request(request, request_id):
    if request.user.role != User.Role.TENANT:
        return HttpResponseForbidden("Only tenants can cancel requests.")

    rental_request = get_object_or_404(
        RentalRequest.objects.select_related("property"),
        pk=request_id,
    )
    if rental_request.tenant_id != request.user.id:
        return HttpResponseForbidden("You cannot cancel this request.")

    if rental_request.status != RentalRequest.Status.PENDING:
        messages.error(request, "Only pending requests can be cancelled.")
        return redirect("my_requests")

    title = rental_request.property.title
    rental_request.delete()
    messages.info(request, f"Cancelled request for {title}.")
    return redirect("my_requests")


@login_required
def dashboard(request):
    if request.user.role != User.Role.LANDLORD:
        return HttpResponseForbidden("Only landlords can access the dashboard.")

    properties = Property.objects.filter(landlord=request.user).annotate(
        request_count=Count("rental_requests")
    )
    rental_requests = RentalRequest.objects.filter(
        property__landlord=request.user
    ).select_related("tenant", "property")

    stats = {
        "properties": properties.count(),
        "pending": rental_requests.filter(
            status=RentalRequest.Status.PENDING
        ).count(),
        "accepted": rental_requests.filter(
            status=RentalRequest.Status.ACCEPTED
        ).count(),
    }

    return render(
        request,
        "rentals/dashboard.html",
        {
            "properties": properties,
            "rental_requests": rental_requests,
            "stats": stats,
        },
    )


@login_required
@require_POST
def update_request_status(request, request_id, action):
    if request.user.role != User.Role.LANDLORD:
        return HttpResponseForbidden("Only landlords can manage requests.")

    status_map = {
        "accept": RentalRequest.Status.ACCEPTED,
        "reject": RentalRequest.Status.REJECTED,
    }
    new_status = status_map.get(action)
    if not new_status:
        return HttpResponseBadRequest("Invalid action.")

    rental_request = get_object_or_404(
        RentalRequest.objects.select_related("property"),
        pk=request_id,
    )
    if rental_request.property.landlord_id != request.user.id:
        return HttpResponseForbidden("You do not own this property.")

    rental_request.status = new_status
    rental_request.save(update_fields=["status"])
    messages.success(request, f"Request marked as {new_status}.")
    return redirect("dashboard")
