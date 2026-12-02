from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import AddOn, Booking, BookingStatus, Branch, CustomerProfile, phone_validator


class StyledMixin:
    """Adds the 'form-control' CSS class to every widget."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                continue
            if isinstance(widget, forms.CheckboxInput):
                continue
            widget.attrs["class"] = (widget.attrs.get("class", "") + " form-control").strip()


class LoginForm(StyledMixin, AuthenticationForm):
    pass


class RegisterForm(StyledMixin, UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=10, validators=[phone_validator], help_text="10-digit mobile number")
    city = forms.CharField(max_length=60)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))

    field_order = ["username", "first_name", "last_name", "email", "phone", "city",
                   "address", "password1", "password2"]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if CustomerProfile.objects.filter(phone=phone).exists():
            raise forms.ValidationError("This phone number is already registered.")
        return phone

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        with transaction.atomic():
            user = super().save(commit=True)
            CustomerProfile.objects.create(
                user=user,
                phone=self.cleaned_data["phone"],
                address=self.cleaned_data["address"],
                city=self.cleaned_data["city"],
            )
        return user


class BookingForm(StyledMixin, forms.ModelForm):
    addons = forms.ModelMultipleChoiceField(
        queryset=AddOn.objects.all(), required=False,
        widget=forms.CheckboxSelectMultiple, label="Extra services",
    )

    class Meta:
        model = Booking
        fields = ["receiver_name", "receiver_phone", "receiver_address", "origin",
                  "destination", "service", "weight_kg", "description", "addons"]
        labels = {"origin": "From branch", "destination": "To branch", "weight_kg": "Weight (kg)",
                  "description": "Parcel description"}
        widgets = {"receiver_address": forms.Textarea(attrs={"rows": 3}),
                   "weight_kg": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        branches = Branch.objects.filter(is_active=True)
        self.fields["origin"].queryset = branches
        self.fields["destination"].queryset = branches


class AdminBookingForm(BookingForm):
    """Admin version: can also pick the customer and change the status."""

    class Meta(BookingForm.Meta):
        fields = ["customer"] + BookingForm.Meta.fields + ["status"]


class StatusUpdateForm(forms.Form):
    status = forms.ChoiceField(choices=BookingStatus.choices)
    location = forms.CharField(max_length=120, required=False)
    remarks = forms.CharField(max_length=200, required=False)


class UserEditForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]


class ProfileForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = CustomerProfile
        fields = ["phone", "city", "address"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}
