"""
seller/models.py
Phase 5 - B2B Seller Profile and Shop models
"""

from django.db import models
from django.conf import settings


class SellerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seller_profile'
    )
    shop_name = models.CharField(max_length=200)
    shop_logo = models.ImageField(upload_to='shops/logos/', blank=True, null=True)
    shop_banner = models.ImageField(upload_to='shops/banners/', blank=True, null=True)
    shop_description = models.TextField(blank=True)
    gst_number = models.CharField(max_length=15, blank=True)
    pan_number = models.CharField(max_length=10, blank=True)
    business_address = models.TextField()
    business_city = models.CharField(max_length=100, blank=True)
    business_state = models.CharField(max_length=100, blank=True)
    business_pincode = models.CharField(max_length=10, blank=True)

    # Bank details
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account = models.CharField(max_length=20, blank=True)
    ifsc_code = models.CharField(max_length=11, blank=True)
    account_holder_name = models.CharField(max_length=200, blank=True)

    # Commission & stats
    commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=10.00,
        help_text="Platform commission percentage"
    )
    total_sales = models.DecimalField(
        max_digits=12, decimal_places=2, default=0.00
    )
    total_earnings = models.DecimalField(
        max_digits=12, decimal_places=2, default=0.00
    )
    is_verified = models.BooleanField(default=False)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.shop_name} ({self.user.username})"

    def commission_amount(self, sale_amount):
        return sale_amount * self.commission_rate / 100

    def net_earnings(self, sale_amount):
        return sale_amount - self.commission_amount(sale_amount)


class SellerPayout(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )

    seller = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name='payouts'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-requested_at']

    def __str__(self):
        return f"{self.seller.shop_name} - ₹{self.amount} ({self.status})"
