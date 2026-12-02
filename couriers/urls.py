from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(
        template_name="couriers/login.html", authentication_form=LoginForm,
        redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # customer pages
    path("my-bookings/", views.my_bookings, name="my_bookings"),
    path("book/", views.booking_create, name="booking_create"),
    path("track/", views.track_search, name="track_search"),
    path("track/<str:tracking_number>/", views.track, name="track"),
    path("api/fare-estimate/", views.fare_estimate, name="fare_estimate"),  # AJAX (fetch)

    # admin pages
    path("manage/", views.admin_dashboard, name="admin_dashboard"),
    path("manage/bookings/", views.booking_list, name="booking_list"),
    path("manage/bookings/<int:pk>/edit/", views.booking_edit, name="booking_edit"),
    path("manage/bookings/<int:pk>/delete/", views.booking_delete, name="booking_delete"),
    path("manage/bookings/<int:pk>/status/", views.update_status, name="update_status"),  # AJAX (fetch)
    path("manage/bookings/<int:pk>/mark-paid/", views.mark_paid, name="mark_paid"),
    path("manage/customers/", views.customer_list, name="customer_list"),
    path("manage/customers/<int:pk>/edit/", views.customer_edit, name="customer_edit"),
    path("manage/customers/<int:pk>/delete/", views.customer_delete, name="customer_delete"),
]
