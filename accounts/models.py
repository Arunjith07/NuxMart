"""
accounts/models.py
Phase 2 - Custom User Model with multi-type support
"""

from django.contrib.auth.models import AbstractUser
from django.db import models

from ecommerce import settings


class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('customer', 'Customer'),
        ('seller', 'B2B Seller'),
        ('delivery', 'Delivery Person'),
        ('admin', 'Admin'),
    )

    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default='customer'
    )
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    is_approved = models.BooleanField(default=True)
    # Sellers start as unapproved until admin approves
    vehicle_number = models.CharField(max_length=20, blank=True)
    vehicle_type = models.CharField(max_length=50, blank=True)  # Bike / Scooter / Van
    license_number = models.CharField(max_length=30, blank=True)
    def is_seller(self):
        return self.user_type == 'seller'

    def is_customer(self):
        return self.user_type == 'customer'

    def get_full_address(self):
        parts = [self.address, self.city, self.state, self.pincode]
        return ', '.join(p for p in parts if p)

    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"


class UserAddress(models.Model):
    """Multiple saved addresses per user"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='addresses'
    )
    label = models.CharField(max_length=50, default='Home')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f"{self.label} - {self.address_line1}, {self.city}"
