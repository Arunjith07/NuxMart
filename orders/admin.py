"""
orders/admin.py
"""

from django.contrib import admin
from .models import Order, OrderItem
from .models import ReturnRequest
from django.shortcuts import render, redirect

@admin.action(description='Assign delivery person to selected orders')
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'quantity', 'price', 'subtotal']

    def subtotal(self, obj):
        return f"₹{obj.subtotal()}"


    def assign_delivery_person(modeladmin, request, queryset):
        # Show a form to select a delivery person
        if request.POST.get('delivery_person_id'):
            delivery_person_id = request.POST.get('delivery_person_id')
            from django.contrib.auth import get_user_model
            User = get_user_model()
            delivery_person = User.objects.get(id=delivery_person_id, user_type='delivery')
            count = queryset.update(assigned_delivery_person=delivery_person)
            modeladmin.message_user(request, f'{count} orders assigned to {delivery_person.username}', messages.SUCCESS)
            return redirect('admin:orders_order_changelist')

        # GET – show intermediate page with dropdown
        from django.contrib.auth import get_user_model
        User = get_user_model()
        delivery_persons = User.objects.filter(user_type='delivery', is_active=True)
        return render(request, 'admin/assign_delivery_person.html', {
            'orders': queryset,
            'delivery_persons': delivery_persons,
            'action': 'assign_delivery_person',
        })

    def mark_as_paid(modeladmin, request, queryset):
        updated = queryset.update(payment_status=True)
        modeladmin.message_user(request, f"{updated} order(s) marked as paid.")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'total_amount', 'assigned_delivery_person', 'status',
                    'payment_method', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_method', 'payment_status', 'created_at']
    list_editable = ['status']
    search_fields = ['order_number', 'user__username', 'user__email',
                     'shipping_name', 'shipping_phone']
    readonly_fields = ['order_number', 'razorpay_order_id', 'razorpay_payment_id',
                       'stripe_session_id', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    ordering = ['-created_at']
    actions = ['mark_confirmed', 'mark_shipped', 'mark_delivered', 'assign_delivery_person','mark_as_paid']

    def mark_confirmed(self, request, queryset):
        queryset.update(status='confirmed')
        self.message_user(request, 'Orders marked as confirmed.')
    mark_confirmed.short_description = 'Mark as Confirmed'

    def mark_shipped(self, request, queryset):
        queryset.update(status='shipped')
        self.message_user(request, 'Orders marked as shipped.')
    mark_shipped.short_description = 'Mark as Shipped'

    def mark_delivered(self, request, queryset):
        queryset.update(status='delivered')
        self.message_user(request, 'Orders marked as delivered.')
    mark_delivered.short_description = 'Mark as Delivered'
@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_item', 'user', 'reason', 'status', 'requested_at')
    list_filter = ('status', 'reason')
    search_fields = ('order_item__product__name', 'user__username')




@admin.action(description='Assign delivery person to selected orders')
def assign_delivery_person(modeladmin, request, queryset):
    if request.POST.get('delivery_person_id'):
        delivery_person_id = request.POST.get('delivery_person_id')
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            delivery_person = User.objects.get(id=delivery_person_id, user_type='delivery')
            count = queryset.update(assigned_delivery_person=delivery_person)
            modeladmin.message_user(request, f'{count} orders assigned to {delivery_person.username}', messages.SUCCESS)
        except User.DoesNotExist:
            modeladmin.message_user(request, 'Selected delivery person not found.', messages.ERROR)
        return redirect('admin:orders_order_changelist')
    # GET – show form
    User = get_user_model()
    delivery_persons = User.objects.filter(user_type='delivery', is_active=True)
    return render(request, 'admin/assign_delivery_person.html', {
        'orders': queryset,
        'delivery_persons': delivery_persons,
        'action': 'assign_delivery_person',
    })