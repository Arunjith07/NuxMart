"""
accounts/admin.py
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, UserAddress


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name',
                    'user_type', 'is_approved', 'is_active','vehicle_number', 'date_joined']
    list_filter = ['user_type', 'is_approved', 'is_active', 'date_joined']
    list_editable = ['is_approved', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone','vehicle_number']
    ordering = ['-date_joined']
    actions = ['approve_sellers', 'deactivate_users']

    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('user_type', 'phone', 'address', 'city', 'state',
                       'pincode', 'profile_picture', 'is_approved')
        }),
        ('Delivery Person', {
            'fields': ('vehicle_number', 'vehicle_type', 'license_number')
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': (
                'email', 'user_type', 'phone',
                'address', 'city', 'state', 'pincode',
                'is_approved',
            )
        }),
        ('Delivery Person', {
            'fields': ('vehicle_number', 'vehicle_type', 'license_number')
        }),
    )

    def approve_sellers(self, request, queryset):
        updated = queryset.filter(user_type='seller').update(is_approved=True)
        self.message_user(request, f'{updated} seller(s) approved successfully.')
    approve_sellers.short_description = 'Approve selected sellers'

    def deactivate_users(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, 'Selected users deactivated.')
    deactivate_users.short_description = 'Deactivate selected users'


@admin.register(UserAddress)
class UserAddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'label', 'city', 'state', 'is_default']
    list_filter = ['state', 'is_default']
    search_fields = ['user__username', 'city', 'pincode']
