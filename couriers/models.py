"""
Database models for the Courier Management System.

Application tables (8):
    branch, customer_profile, service_type, add_on,
    booking, booking_add_on (junction table), payment, tracking_event
Django system tables (auth_user, sessions ...) are NOT counted.
"""
import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


def check_constraint(condition, name, message=None):
    """CheckConstraint helper that works on Django 4.2 ('check=') and 5.1+ ('condition=')."""
    kwargs = {"name": name}
    if message:
        kwargs["violation_error_message"] = message
    try:
        return models.CheckConstraint(condition=condition, **kwargs)
    except TypeError:
        return models.CheckConstraint(check=condition, **kwargs)


phone_validator = RegexValidator(r"^\d{10}$", "Enter a 10-digit mobile number (digits only).")


class BookingStatus(models.TextChoices):
    BOOKED = "BOOKED", "Booked"
    PICKED_UP = "PICKED_UP", "Picked up"
    IN_TRANSIT = "IN_TRANSIT", "In transit"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY", "Out for delivery"
    DELIVERED = "DELIVERED", "Delivered"
    CANCELLED = "CANCELLED", "Cancelled"


# Normal progress of a parcel (CANCELLED is outside this flow)
STATUS_FLOW = ["BOOKED", "PICKED_UP", "IN_TRANSIT", "OUT_FOR_DELIVERY", "DELIVERED"]


class PaymentMethod(models.TextChoices):
    CASH = "CASH", "Cash"
    UPI = "UPI", "UPI"
    CARD = "CARD", "Card"


class PaymentStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PAID = "PAID", "Paid"


# 1 ------------------------------------------------------------------ Branch
class Branch(models.Model):
    code = models.CharField(max_length=10, unique=True)  # UNIQUE
    name = models.CharField(max_length=100)  # NOT NULL
    city = models.CharField(max_length=60)
    phone = models.CharField(max_length=15)
    is_active = models.BooleanField(default=True)  # DEFAULT

    class Meta:
        db_table = "branch"
        ordering = ["city"]

    def __str__(self):
        return f"{self.city} ({self.code})"


# 2 --------------------------------------------------------- CustomerProfile
class CustomerProfile(models.Model):
    """Extra details for a registered customer (1-to-1 with Django's auth_user)."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=10, unique=True, validators=[phone_validator])
    address = models.TextField()
    city = models.CharField(max_length=60)
    created_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "customer_profile"
        ordering = ["-created_on"]

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username

    def __str__(self):
        return f"{self.full_name} ({self.user.username})"


# 3 ------------------------------------------------------------ ServiceType
class ServiceType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    rate_per_kg = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("50.00"))
    base_charge = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("30.00"))
    est_days = models.PositiveSmallIntegerField(default=3)

    class Meta:
        db_table = "service_type"
        ordering = ["est_days"]
        constraints = [
            check_constraint(Q(rate_per_kg__gt=0), "chk_service_rate_positive"),
            check_constraint(Q(est_days__gt=0), "chk_service_days_positive"),
        ]

    def __str__(self):
        return f"{self.name} (~{self.est_days} day{'s' if self.est_days != 1 else ''})"


# 4 ------------------------------------------------------------------ AddOn
class AddOn(models.Model):
    name = models.CharField(max_length=60, unique=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "add_on"
        ordering = ["name"]
        constraints = [check_constraint(Q(price__gte=0), "chk_addon_price_nonneg")]

    def __str__(self):
        return f"{self.name} (+₹{self.price})"


def calculate_fare(service, weight, addons):
    """fare = base charge + rate per kg x weight + sum(add-on prices)"""
    total = service.base_charge + service.rate_per_kg * Decimal(str(weight))
    for addon in addons:
        total += addon.price
    return total.quantize(Decimal("0.01"))


# 5 ----------------------------------------------------------------- Booking
class Booking(models.Model):
    tracking_number = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name="bookings")
    receiver_name = models.CharField(max_length=100)
    receiver_phone = models.CharField(max_length=10, validators=[phone_validator])
    receiver_address = models.TextField()
    origin = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="outgoing_bookings")
    destination = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="incoming_bookings")
    service = models.ForeignKey(ServiceType, on_delete=models.PROTECT, related_name="bookings")
    # Many-to-many with a junction table (booking_add_on)
    addons = models.ManyToManyField(AddOn, through="BookingAddOn", blank=True, related_name="bookings")
    weight_kg = models.DecimalField(
        max_digits=6, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("500"))],
    )
    description = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"), editable=False)
    status = models.CharField(max_length=20, choices=BookingStatus.choices, default=BookingStatus.BOOKED)
    booked_on = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "booking"
        ordering = ["-booked_on", "-id"]
        constraints = [
            check_constraint(Q(weight_kg__gt=0), "chk_booking_weight_positive",
                             "Weight must be greater than zero."),
            check_constraint(Q(amount__gte=0), "chk_booking_amount_nonneg"),
            check_constraint(~Q(origin=F("destination")), "chk_booking_origin_ne_destination",
                             "Origin and destination branch must be different."),
            check_constraint(Q(status__in=BookingStatus.values), "chk_booking_status_valid"),
        ]

    def __str__(self):
        return self.tracking_number

    # ---- helpers -----------------------------------------------------------
    @staticmethod
    def _new_tracking_number():
        while True:
            number = "CMS" + timezone.now().strftime("%y%m%d") + uuid.uuid4().hex[:5].upper()
            if not Booking.objects.filter(tracking_number=number).exists():
                return number

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = self._new_tracking_number()
        super().save(*args, **kwargs)

    @property
    def step_index(self):
        return STATUS_FLOW.index(self.status) if self.status in STATUS_FLOW else None

    def default_location(self, status):
        if status == BookingStatus.IN_TRANSIT:
            return f"In transit: {self.origin.city} to {self.destination.city}"
        if status in (BookingStatus.OUT_FOR_DELIVERY, BookingStatus.DELIVERED):
            return self.destination.city
        return self.origin.city

    def recalculate(self):
        """Recompute the fare (after add-ons / weight / service changes) and sync a pending payment."""
        self.amount = calculate_fare(self.service, self.weight_kg, self.addons.all())
        self.save(update_fields=["amount"])
        Payment.objects.filter(booking=self, status=PaymentStatus.PENDING).update(amount=self.amount)

    def finalize_new(self):
        """Call once after a brand-new booking (and its add-ons) is saved."""
        self.recalculate()
        Payment.objects.get_or_create(booking=self, defaults={"amount": self.amount})
        TrackingEvent.objects.create(
            booking=self, status=BookingStatus.BOOKED,
            location=self.origin.city, remarks="Booking created",
        )

    def change_status(self, new_status, location="", remarks=""):
        """Update the status and write a row to tracking_event."""
        self.status = new_status
        self.save(update_fields=["status"])
        TrackingEvent.objects.create(
            booking=self, status=new_status,
            location=location or self.default_location(new_status),
            remarks=remarks,
        )


# 6 ------------------------------------------------- BookingAddOn (junction)
class BookingAddOn(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="booking_addons")
    addon = models.ForeignKey(AddOn, on_delete=models.PROTECT, related_name="booking_addons")
    added_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "booking_add_on"
        constraints = [
            models.UniqueConstraint(fields=["booking", "addon"], name="uq_booking_addon"),
        ]

    def __str__(self):
        return f"{self.booking} + {self.addon.name}"


# 7 ----------------------------------------------------------------- Payment
class Payment(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="payment")
    method = models.CharField(max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    paid_on = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payment"
        constraints = [check_constraint(Q(amount__gte=0), "chk_payment_amount_nonneg")]

    def __str__(self):
        return f"{self.booking} - {self.status}"


# 8 ----------------------------------------------------------- TrackingEvent
class TrackingEvent(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=20, choices=BookingStatus.choices)
    location = models.CharField(max_length=120)
    remarks = models.CharField(max_length=200, blank=True)
    event_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "tracking_event"
        ordering = ["-event_time", "-id"]

    def __str__(self):
        return f"{self.booking} - {self.status} @ {self.location}"
