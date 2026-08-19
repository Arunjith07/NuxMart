"""
seller/admin.py
"""

from django.contrib import admin
from .models import SellerProfile, SellerPayout


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ['shop_name', 'user', 'business_city', 'commission_rate',
                    'total_sales', 'is_verified', 'created_at']
    list_filter = ['is_verified', 'business_state']
    list_editable = ['commission_rate', 'is_verified']
    search_fields = ['shop_name', 'user__username', 'gst_number', 'pan_number']
    readonly_fields = ['total_sales', 'total_earnings', 'created_at', 'updated_at']
    actions = ['verify_sellers']

    def verify_sellers(self, request, queryset):
        count = queryset.update(is_verified=True)
        self.message_user(request, f'{count} seller(s) verified.')
    verify_sellers.short_description = 'Verify selected sellers'


@admin.register(SellerPayout)
class SellerPayoutAdmin(admin.ModelAdmin):
    list_display = ['seller', 'amount', 'status', 'requested_at', 'processed_at']
    list_filter = ['status', 'requested_at']
    list_editable = ['status']
    search_fields = ['seller__shop_name', 'transaction_id']
    readonly_fields = ['requested_at']
