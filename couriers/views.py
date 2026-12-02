from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .decorators import admin_required
from .forms import (AdminBookingForm, BookingForm, ProfileForm, RegisterForm,
                    StatusUpdateForm, UserEditForm)
from .models import (STATUS_FLOW, AddOn, Booking, BookingStatus, CustomerProfile, Payment,
                     PaymentMethod, PaymentStatus, ServiceType, TrackingEvent, calculate_fare)


# ------------------------------------------------------------------ public
def home(request):
    return render(request, "couriers/home.html", {"services": ServiceType.objects.all()})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome! Your account has been created.")
        return redirect("dashboard")
    return render(request, "couriers/register.html", {"form": form})


@login_required
def dashboard(request):
    """Send each role to its own home page."""
    return redirect("admin_dashboard" if request.user.is_staff else "my_bookings")


# ---------------------------------------------------------------- customer
@login_required
def my_bookings(request):
    if request.user.is_staff:
        return redirect("booking_list")
    profile = getattr(request.user, "profile", None)
    if profile is None:
        messages.error(request, "No customer profile is linked to this account. Please contact the admin.")
        return redirect("home")

    # Server-side restriction: only THIS customer's bookings are ever queried
    qs = Booking.objects.filter(customer=profile).select_related("origin", "destination", "service")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(Q(tracking_number__icontains=q) | Q(receiver_name__icontains=q))
    if status:
        qs = qs.filter(status=status)
    return render(request, "couriers/my_bookings.html", {
        "bookings": qs, "q": q, "status": status, "statuses": BookingStatus.choices,
    })


@login_required
def booking_create(request):
    is_admin = request.user.is_staff
    if not is_admin and getattr(request.user, "profile", None) is None:
        messages.error(request, "No customer profile is linked to this account.")
        return redirect("home")

    form_class = AdminBookingForm if is_admin else BookingForm
    form = form_class(request.POST or None)
    if is_admin:
        form.fields.pop("status", None)  # new bookings always start as BOOKED

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            booking = form.save(commit=False)
            if not is_admin:
                booking.customer = request.user.profile
            booking.save()
            form.save_m2m()
            booking.finalize_new()
        messages.success(request, f"Booking confirmed! Tracking number: {booking.tracking_number}")
        return redirect("track", tracking_number=booking.tracking_number)
    return render(request, "couriers/booking_form.html", {
        "form": form, "title": "Book a courier", "is_edit": False,
    })


@login_required
def track_search(request):
    number = request.GET.get("tracking_number", "").strip().upper()
    if not number:
        return redirect("dashboard")
    return redirect("track", tracking_number=number)


@login_required
def track(request, tracking_number):
    booking = (Booking.objects
               .select_related("customer__user", "origin", "destination", "service")
               .filter(tracking_number=tracking_number.upper()).first())
    # Customers can only open their own bookings; admin can open any
    if booking and not request.user.is_staff:
        profile = getattr(request.user, "profile", None)
        if profile is None or booking.customer_id != profile.id:
            booking = None
    if booking is None:
        messages.error(request, "No booking with that tracking number was found in your account.")
        return redirect("dashboard")

    idx = booking.step_index
    delivered = booking.status == BookingStatus.DELIVERED
    steps = [{
        "label": BookingStatus(code).label,
        "done": idx is not None and (i < idx or delivered),
        "current": idx is not None and i == idx and not delivered,
    } for i, code in enumerate(STATUS_FLOW)]

    return render(request, "couriers/track.html", {
        "booking": booking,
        "steps": steps,
        "events": booking.events.all(),
        "booking_addons": booking.booking_addons.select_related("addon"),
        "payment": getattr(booking, "payment", None),
        "statuses": BookingStatus.choices,
        "methods": PaymentMethod.choices,
    })


@login_required
@require_GET
def fare_estimate(request):
    """AJAX endpoint used by the booking form (fetch API)."""
    try:
        service = ServiceType.objects.get(pk=request.GET.get("service"))
        weight = Decimal(request.GET.get("weight", ""))
        if weight <= 0:
            raise ValueError
    except (ServiceType.DoesNotExist, ValueError, TypeError, InvalidOperation):
        return JsonResponse({"ok": False, "error": "Choose a service and enter a valid weight."}, status=400)
    ids = [i for i in request.GET.getlist("addons") if i.isdigit()]
    amount = calculate_fare(service, weight, AddOn.objects.filter(pk__in=ids))
    return JsonResponse({"ok": True, "amount": str(amount), "est_days": service.est_days})


# ------------------------------------------------------------------- admin
@admin_required
def admin_dashboard(request):
    counts = {row["status"]: row["n"] for row in Booking.objects.values("status").annotate(n=Count("id"))}
    stats = [{"code": c, "label": l, "count": counts.get(c, 0)} for c, l in BookingStatus.choices]
    paid = Payment.objects.filter(status=PaymentStatus.PAID).aggregate(t=Sum("amount"))["t"] or 0
    pending = Payment.objects.filter(status=PaymentStatus.PENDING).aggregate(t=Sum("amount"))["t"] or 0
    return render(request, "couriers/admin_dashboard.html", {
        "total_bookings": Booking.objects.count(),
        "total_customers": CustomerProfile.objects.count(),
        "revenue": paid, "pending_amount": pending, "stats": stats,
        "recent": Booking.objects.select_related("customer__user", "origin", "destination")[:6],
    })


@admin_required
def booking_list(request):
    qs = Booking.objects.select_related("customer__user", "origin", "destination", "service", "payment")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(Q(tracking_number__icontains=q) | Q(receiver_name__icontains=q)
                       | Q(customer__user__username__icontains=q))
    if status:
        qs = qs.filter(status=status)
    return render(request, "couriers/booking_list.html", {
        "bookings": qs, "q": q, "status": status, "statuses": BookingStatus.choices,
    })


@admin_required
def booking_edit(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    old_status = booking.status  # remember before the form changes the instance
    form = AdminBookingForm(request.POST or None, instance=booking)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            booking = form.save()
            booking.recalculate()
            if booking.status != old_status:
                TrackingEvent.objects.create(
                    booking=booking, status=booking.status,
                    location=booking.default_location(booking.status),
                    remarks="Status updated by admin")
        messages.success(request, f"Booking {booking.tracking_number} updated.")
        return redirect("track", tracking_number=booking.tracking_number)
    return render(request, "couriers/booking_form.html", {
        "form": form, "title": f"Edit booking {booking.tracking_number}", "is_edit": True,
    })


@admin_required
def booking_delete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == "POST":
        number = booking.tracking_number
        booking.delete()
        messages.success(request, f"Booking {number} deleted.")
        return redirect("booking_list")
    return render(request, "couriers/confirm_delete.html", {
        "label": f"booking {booking.tracking_number}",
        "warning": "Its payment, add-on links and tracking history will also be deleted.",
        "cancel_url": "booking_list",
    })


@admin_required
@require_POST
def update_status(request, pk):
    """Change the status of a booking. Works with fetch() (JSON) and with a normal form POST."""
    booking = get_object_or_404(Booking, pk=pk)
    form = StatusUpdateForm(request.POST)
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if not form.is_valid():
        if is_ajax:
            return JsonResponse({"ok": False, "error": "Invalid status."}, status=400)
        messages.error(request, "Invalid status.")
        return redirect("track", tracking_number=booking.tracking_number)

    booking.change_status(form.cleaned_data["status"], form.cleaned_data["location"],
                          form.cleaned_data["remarks"])
    text = f"{booking.tracking_number} is now '{booking.get_status_display()}'."
    if is_ajax:
        return JsonResponse({"ok": True, "status": booking.status,
                             "label": booking.get_status_display(), "message": text})
    messages.success(request, text)
    return redirect("track", tracking_number=booking.tracking_number)


@admin_required
@require_POST
def mark_paid(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    payment, _ = Payment.objects.get_or_create(booking=booking, defaults={"amount": booking.amount})
    method = request.POST.get("method")
    if method in PaymentMethod.values:
        payment.method = method
    payment.status = PaymentStatus.PAID
    payment.paid_on = timezone.now()
    payment.save()
    messages.success(request, f"Payment for {booking.tracking_number} marked as paid.")
    return redirect("track", tracking_number=booking.tracking_number)


@admin_required
def customer_list(request):
    qs = CustomerProfile.objects.select_related("user").annotate(total_bookings=Count("bookings"))
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(user__username__icontains=q) | Q(user__first_name__icontains=q)
                       | Q(user__last_name__icontains=q) | Q(user__email__icontains=q)
                       | Q(phone__icontains=q))
    return render(request, "couriers/customer_list.html", {"customers": qs, "q": q})


@admin_required
def customer_edit(request, pk):
    profile = get_object_or_404(CustomerProfile.objects.select_related("user"), pk=pk)
    user_form = UserEditForm(request.POST or None, instance=profile.user)
    profile_form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and all([user_form.is_valid(), profile_form.is_valid()]):
        with transaction.atomic():
            user_form.save()
            profile_form.save()
        messages.success(request, f"Details of {profile.full_name} updated.")
        return redirect("customer_list")
    return render(request, "couriers/customer_form.html", {
        "user_form": user_form, "profile_form": profile_form, "profile": profile,
        "bookings": profile.bookings.select_related("origin", "destination", "service"),
    })


@admin_required
def customer_delete(request, pk):
    profile = get_object_or_404(CustomerProfile.objects.select_related("user"), pk=pk)
    if request.method == "POST":
        name = profile.full_name
        profile.user.delete()  # cascades to profile -> bookings -> payment/events/add-ons
        messages.success(request, f"Customer {name} and all their bookings were deleted.")
        return redirect("customer_list")
    return render(request, "couriers/confirm_delete.html", {
        "label": f"customer {profile.full_name}",
        "warning": "ALL of this customer's bookings, payments and tracking history will also be deleted.",
        "cancel_url": "customer_list",
    })
