from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import get_user_model
from orders.models import Order
from accounts.decorators import delivery_required  # we'll create this


@login_required
def delivery_dashboard(request):
    # Only delivery users can access
    if request.user.user_type != 'delivery':
        messages.error(request, 'Access denied.')
        return redirect('store:home')

    # All orders assigned to this delivery person (excluding cancelled)
    all_orders = Order.objects.filter(
        assigned_delivery_person=request.user
    ).exclude(status='cancelled').order_by('-created_at')

    # Group by status for the stats cards
    pending_pickup = all_orders.filter(status='shipped')
    out_for_delivery = all_orders.filter(status='out_for_delivery')
    delivered = all_orders.filter(status='delivered')

    context = {
        'all_orders': all_orders,
        'pending_pickup': pending_pickup,
        'out_for_delivery': out_for_delivery,
        'delivered': delivered,
    }
    return render(request, 'delivery/dashboard.html', context)


@login_required
def pickup_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, assigned_delivery_person=request.user)
    if order.status != 'shipped':
        messages.warning(request, 'This order cannot be picked up now.')
        return redirect('delivery:dashboard')

    order.status = 'out_for_delivery'
    order.picked_up_at = timezone.now()
    order.save()
    messages.success(request, f'Order #{order.order_number} picked up. Out for delivery!')
    return redirect('delivery:dashboard')


@login_required
def deliver_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, assigned_delivery_person=request.user)
    if order.status != 'out_for_delivery':
        messages.warning(request, 'This order is not out for delivery.')
        return redirect('delivery:dashboard')

    order.status = 'delivered'
    order.delivered_at = timezone.now()
    order.save()
    messages.success(request, f'Order #{order.order_number} delivered successfully!')
    return redirect('delivery:dashboard')


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, assigned_delivery_person=request.user)

    # Get all seller addresses (unique sellers)
    order_items = order.items.select_related('seller').all()
    sellers = set()
    for item in order_items:
        if item.seller:
            sellers.add(item.seller)
    # For simplicity, we'll just show the first seller's address, or we can show all
    # We'll pass sellers list to template

    context = {
        'order': order,
        'order_items': order_items,
        'sellers': sellers,
        'can_pickup': order.status == 'shipped',
        'can_deliver': order.status == 'out_for_delivery',
    }
    return render(request, 'delivery/order_detail.html', context)
@login_required
def mark_paid(request, order_id):
    order = get_object_or_404(Order, id=order_id, assigned_delivery_person=request.user)
    if order.payment_method != 'cod':
        messages.error(request, 'This order is not COD.')
        return redirect('delivery:order_detail', order_id=order.id)
    if order.status != 'delivered':
        messages.error(request, 'Order must be delivered before marking as paid.')
        return redirect('delivery:order_detail', order_id=order.id)
    if order.payment_status:
        messages.warning(request, 'Order already marked as paid.')
        return redirect('delivery:order_detail', order_id=order.id)

    order.payment_status = True
    order.save()
    messages.success(request, f'Order #{order.order_number} marked as paid (COD).')
    return redirect('delivery:order_detail', order_id=order.id)