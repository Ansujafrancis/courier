"""python manage.py seed_data  ->  creates an admin, sample customers and sample bookings."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from couriers.models import (STATUS_FLOW, AddOn, Booking, Branch, CustomerProfile, Payment,
                             PaymentMethod, PaymentStatus, ServiceType, TrackingEvent)

BRANCHES = [("BLR", "Bengaluru Hub", "Bengaluru", "8000000001"),
            ("BOM", "Mumbai Central", "Mumbai", "8000000002"),
            ("DEL", "Delhi Gateway", "Delhi", "8000000003"),
            ("MAA", "Chennai Express Point", "Chennai", "8000000004"),
            ("HYD", "Hyderabad Depot", "Hyderabad", "8000000005")]
SERVICES = [("Standard", "40.00", "30.00", 5), ("Express", "70.00", "50.00", 2),
            ("Overnight", "120.00", "80.00", 1)]
ADDONS = [("Insurance", "50.00"), ("Fragile Handling", "40.00"),
          ("SMS Alerts", "10.00"), ("Signature on Delivery", "20.00")]
CUSTOMERS = [("rahul_k", "Rahul", "Kumar", "rahul@example.com", "9876543210", "Bengaluru", "12 MG Road, Bengaluru"),
             ("priya_s", "Priya", "Sharma", "priya@example.com", "9123456780", "Chennai", "45 Anna Salai, Chennai"),
             ("amit_v", "Amit", "Verma", "amit@example.com", "9988776655", "Delhi", "7 Connaught Place, Delhi")]
# customer, receiver, phone, address, from, to, service, kg, add-ons, final status, days ago
BOOKINGS = [
    ("rahul_k", "Sneha Patil", "9000000011", "21 Marine Drive, Mumbai", "BLR", "BOM", "Express", "2.5", ["Insurance"], "DELIVERED", 6),
    ("rahul_k", "Vikram Singh", "9000000012", "9 Karol Bagh, Delhi", "BLR", "DEL", "Standard", "5", ["Fragile Handling"], "IN_TRANSIT", 2),
    ("rahul_k", "Meena Iyer", "9000000013", "3 T Nagar, Chennai", "BLR", "MAA", "Standard", "1.2", [], "BOOKED", 0),
    ("rahul_k", "Arjun Reddy", "9000000014", "88 Banjara Hills, Hyderabad", "BLR", "HYD", "Express", "4", ["SMS Alerts"], "OUT_FOR_DELIVERY", 3),
    ("priya_s", "Kiran Shah", "9000000015", "14 Bandra West, Mumbai", "MAA", "BOM", "Overnight", "3", ["Insurance", "SMS Alerts"], "IN_TRANSIT", 1),
    ("priya_s", "Divya Nair", "9000000016", "5 Indiranagar, Bengaluru", "HYD", "BLR", "Standard", "8", ["Signature on Delivery"], "DELIVERED", 9),
    ("priya_s", "Rohan Gupta", "9000000017", "60 Saket, Delhi", "DEL", "HYD", "Express", "0.5", [], "CANCELLED", 4),
]


class Command(BaseCommand):
    help = "Create demo data (admin user, customers, branches, services, bookings)."

    def handle(self, *args, **options):
        for code, name, city, phone in BRANCHES:
            Branch.objects.get_or_create(code=code, defaults={"name": name, "city": city, "phone": phone})
        for name, rate, base, days in SERVICES:
            ServiceType.objects.get_or_create(name=name, defaults={
                "rate_per_kg": Decimal(rate), "base_charge": Decimal(base), "est_days": days})
        for name, price in ADDONS:
            AddOn.objects.get_or_create(name=name, defaults={"price": Decimal(price)})

        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "Admin@123",
                                          first_name="Courier", last_name="Admin")
        for username, first, last, email, phone, city, address in CUSTOMERS:
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(username, email, "Customer@123",
                                                first_name=first, last_name=last)
                CustomerProfile.objects.create(user=user, phone=phone, city=city, address=address)

        if Booking.objects.exists():
            self.stdout.write("Bookings already exist - skipping sample bookings.")
        else:
            for row in BOOKINGS:
                self.make_booking(*row)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Admin    : admin   / Admin@123")
        self.stdout.write("Customers: rahul_k, priya_s, amit_v  / Customer@123  (amit_v has no bookings)")

    def make_booking(self, username, receiver, phone, address, origin, dest, service, kg,
                     addon_names, final_status, days_ago):
        now = timezone.now()
        start = now - timedelta(days=days_ago)
        booking = Booking(
            customer=CustomerProfile.objects.get(user__username=username),
            receiver_name=receiver, receiver_phone=phone, receiver_address=address,
            origin=Branch.objects.get(code=origin), destination=Branch.objects.get(code=dest),
            service=ServiceType.objects.get(name=service), weight_kg=Decimal(kg),
            description="Sample parcel", booked_on=start)
        booking.save()
        booking.addons.set(AddOn.objects.filter(name__in=addon_names))
        booking.finalize_new()

        if final_status == "CANCELLED":
            path = ["CANCELLED"]
        else:
            path = STATUS_FLOW[1:STATUS_FLOW.index(final_status) + 1]
        for status in path:
            booking.change_status(status)

        # spread the history over time so the tracking page looks realistic
        for i, event in enumerate(TrackingEvent.objects.filter(booking=booking).order_by("id")):
            TrackingEvent.objects.filter(pk=event.pk).update(event_time=start + timedelta(hours=8 * i))

        if final_status == "DELIVERED":
            Payment.objects.filter(booking=booking).update(
                status=PaymentStatus.PAID, method=PaymentMethod.UPI, paid_on=now - timedelta(days=days_ago - 1))
