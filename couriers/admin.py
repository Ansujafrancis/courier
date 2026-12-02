from django.contrib import admin

from .models import AddOn, Booking, BookingAddOn, Branch, CustomerProfile, Payment, ServiceType, TrackingEvent


class BookingAddOnInline(admin.TabularInline):
    model = BookingAddOn
    extra = 0


class EventInline(admin.TabularInline):
    model = TrackingEvent
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("tracking_number", "customer", "origin", "destination", "service", "amount", "status")
    list_filter = ("status", "service")
    search_fields = ("tracking_number", "receiver_name")
    inlines = [BookingAddOnInline, EventInline]


admin.site.register(Branch)
admin.site.register(CustomerProfile)
admin.site.register(ServiceType)
admin.site.register(AddOn)
admin.site.register(Payment)
admin.site.register(TrackingEvent)
