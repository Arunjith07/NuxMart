"""
orders/views.py
Checkout, order confirmation, order history
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from ecommerce import settings
from store.models import Cart, CartItem
from accounts.models import UserAddress
from .models import Order, OrderItem, ReturnRequest
from django.template.loader import get_template
from xhtml2pdf import pisa
from io import BytesIO
from django.http import HttpResponse
from .forms import ReturnRequestForm
from .utils import validate_indian_pincode
from django import forms
from decimal import Decimal
import uuid
@login_required
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user)
    items = cart.items.select_related('product').all()

    if not items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('store:cart')

    # Stock validation (unchanged)
    for item in items:
        if item.quantity > item.product.stock:
            messages.error(
                request,
                f'Only {item.product.stock} units of "{item.product.name}" available.'
            )
            return redirect('store:cart')

    subtotal = cart.get_total()

    # Shipping: free if subtotal >= 500, else apply delivery charge
    if subtotal >= 500:
        shipping = 0  # free
        delivery_charge = settings.DELIVERY_CHARGE  # added
    else:
        shipping = settings.DELIVERY_CHARGE  # added
        delivery_charge = 0  # free

    grand_total = subtotal + shipping + delivery_charge  # only one charge added

    addresses = request.user.addresses.all()
    default_address = addresses.filter(is_default=True).first() or addresses.first()
    if request.method == 'POST':
        pincode = request.POST.get('shipping_pincode', '').strip()


    return render(request, 'orders/checkout.html', {
        'items': items,
        'subtotal': subtotal,
        'shipping': shipping,
        'delivery_charge': delivery_charge,# now correctly computed
        'grand_total': grand_total,
        'addresses': addresses,
        'default_address': default_address,
        'razorpay_key': settings.RAZORPAY_KEY_ID,   # import settings at top
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
    })






@login_required
def order_success(request, order_id):
    '''order = get_object_or_404(Order, id=order_id, user=request.user)

    #grand_total = order.total_amount + order.shipping_charge + order.delivery_charge

    return render(request, 'orders/order_success.html', {'order': order})'''
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Apply the same rule to show the breakdown on the success page
    if order.subtotal >= 500:
        shipping = 0  # free
        delivery_charge = settings.DELIVERY_CHARGE  # added
    else:
        shipping = settings.DELIVERY_CHARGE  # added
        delivery_charge = 0  # free

    return render(request, 'orders/order_success.html', {
        'order': order,
        'shipping': shipping,
        'delivery_charge': delivery_charge,
    })


@login_required
def order_failed(request):
    return render(request, 'orders/order_failed.html')


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'orders/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/order_detail.html', {'order': order})


@login_required
def cancel_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if order.status in ('pending', 'confirmed'):
        order.status = 'cancelled'
        order.save()
        # Restore stock
        for item in order.items.select_related('product').all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save()
        messages.success(request, f'Order {order.order_number} cancelled.')
    else:
        messages.error(request, 'This order cannot be cancelled at this stage.')
    return redirect('orders:order_detail', order_number=order_number)

@login_required
def invoice_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    context = {
        'order': order,
        'order_items': order.items.select_related('product', 'seller'),
        'total_amount': order.total_amount,
        'shipping': order.shipping_charge,
        'grand_total': order.grand_total(),
    }

    # PDF download requested?
    if request.GET.get('pdf') == '1':
        template = get_template('orders/invoice.html')
        html = template.render(context)
        result = BytesIO()
        pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
        if not pdf.err:
            return HttpResponse(result.getvalue(), content_type='application/pdf')

    return render(request, 'orders/invoice.html', context)


@login_required
def request_return(request, item_id):
    order_item = get_object_or_404(OrderItem, id=item_id, order__user=request.user)

    # Check if already returned
    if ReturnRequest.objects.filter(order_item=order_item).exists():
        messages.warning(request, 'Return already requested for this item.')
        return redirect('orders:order_detail', order_number=order_item.order.order_number)

    # Only allowed if order is delivered
    if order_item.order.status != 'delivered':
        messages.error(request, 'You can only return delivered items.')
        return redirect('orders:order_detail', order_number=order_item.order.order_number)

    if request.method == 'POST':
        form = ReturnRequestForm(request.POST)
        if form.is_valid():
            return_req = form.save(commit=False)
            return_req.order_item = order_item
            return_req.user = request.user
            return_req.refund_amount = order_item.price * order_item.quantity  # auto-calc
            return_req.save()
            messages.success(request, 'Return request submitted. We will review it soon.')
            return redirect('orders:order_detail', order_number=order_item.order.order_number)
    else:
        form = ReturnRequestForm()

    return render(request, 'orders/request_return.html', {
        'form': form,
        'order_item': order_item,
    })