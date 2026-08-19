"""
payments/views.py
Phase 6 - Razorpay, Stripe, and Cash on Delivery payment handling
"""

import json
import razorpay
import stripe
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.conf import settings
from store.models import Cart
from orders.models import Order, OrderItem

# Razorpay client
razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)

# Stripe key
stripe.api_key = settings.STRIPE_SECRET_KEY


def _create_order_from_cart(request, payment_method, shipping_data):
    """Helper: create Order + OrderItems from cart, reduce stock"""
    cart = Cart.objects.get(user=request.user)
    items = cart.items.select_related('product').all()

    subtotal = cart.get_total()
    shipping_charge = 50 if subtotal < 500 else 0
    grand_total = subtotal + shipping_charge

    order = Order.objects.create(
        user=request.user,
        subtotal=subtotal,
        shipping_charge=shipping_charge,
        total_amount=grand_total,
        payment_method=payment_method,
        shipping_name=shipping_data.get('name', request.user.get_full_name()),
        shipping_phone=shipping_data.get('phone', request.user.phone),
        shipping_address=shipping_data.get('address', request.user.address),
        shipping_city=shipping_data.get('city', request.user.city),
        shipping_state=shipping_data.get('state', request.user.state),
        shipping_pincode=shipping_data.get('pincode', request.user.pincode),
    )

    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            seller=item.product.seller,
            product_name=item.product.name,
            product_sku=item.product.sku,
            quantity=item.quantity,
            price=item.product.price,
        )
        # Reduce stock
        item.product.stock -= item.quantity
        item.product.save()

    # Clear cart
    cart.items.all().delete()

    return order


# ─────────────────────────── RAZORPAY ───────────────────────────

@login_required
@require_POST
def create_razorpay_order(request):
    try:
        data = json.loads(request.body)
        shipping_data = data.get('shipping', {})

        cart = Cart.objects.get(user=request.user)
        subtotal = cart.get_total()
        shipping_charge = 50 if subtotal < 500 else 0
        grand_total = subtotal + shipping_charge

        # Create Razorpay order (amount in paise)
        rz_order = razorpay_client.order.create({
            'amount': int(grand_total * 100),
            'currency': 'INR',
            'payment_capture': '1',
            'notes': {
                'user_id': str(request.user.id),
                'username': request.user.username,
            }
        })

        # Store shipping data in session temporarily
        request.session['pending_shipping'] = shipping_data
        request.session['pending_rz_order_id'] = rz_order['id']

        return JsonResponse({
            'success': True,
            'order_id': rz_order['id'],
            'amount': int(grand_total * 100),
            'currency': 'INR',
            'key': settings.RAZORPAY_KEY_ID,
            'name': 'ShopHub',
            'description': f'Order for {request.user.username}',
            'prefill': {
                'name': request.user.get_full_name(),
                'email': request.user.email,
                'contact': request.user.phone,
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
def razorpay_callback(request):
    if request.method == 'POST':
        payment_data = request.POST.dict()
        try:
            # Verify payment signature
            razorpay_client.utility.verify_payment_signature({
                'razorpay_order_id': payment_data['razorpay_order_id'],
                'razorpay_payment_id': payment_data['razorpay_payment_id'],
                'razorpay_signature': payment_data['razorpay_signature'],
            })

            # Signature verified — create the order
            shipping_data = request.session.pop('pending_shipping', {})
            order = _create_order_from_cart(request, 'razorpay', shipping_data)

            order.payment_status = True
            order.status = 'confirmed'
            order.razorpay_order_id = payment_data['razorpay_order_id']
            order.razorpay_payment_id = payment_data['razorpay_payment_id']
            order.save()

            return redirect('orders:order_success', order_id=order.id)

        except razorpay.errors.SignatureVerificationError:
            messages.error(request, 'Payment verification failed. Please contact support.')
            return redirect('orders:order_failed')
        except Exception as e:
            messages.error(request, f'Something went wrong: {str(e)}')
            return redirect('orders:order_failed')

    return redirect('store:home')


# ─────────────────────────── STRIPE ───────────────────────────

@login_required
def stripe_checkout(request):
    try:
        cart = Cart.objects.get(user=request.user)
        items = cart.items.select_related('product').all()

        # Save shipping to session
        shipping_data = {
            'name': request.POST.get('shipping_name', request.user.get_full_name()),
            'phone': request.POST.get('shipping_phone', request.user.phone),
            'address': request.POST.get('shipping_address', request.user.address),
            'city': request.POST.get('shipping_city', request.user.city),
            'state': request.POST.get('shipping_state', request.user.state),
            'pincode': request.POST.get('shipping_pincode', request.user.pincode),
        }
        request.session['pending_shipping'] = shipping_data

        line_items = []
        for item in items:
            line_items.append({
                'price_data': {
                    'currency': 'inr',
                    'product_data': {
                        'name': item.product.name,
                        'description': item.product.short_description or item.product.name,
                    },
                    'unit_amount': int(item.product.price * 100),
                },
                'quantity': item.quantity,
            })

        # Add shipping
        subtotal = cart.get_total()
        if subtotal < 500:
            line_items.append({
                'price_data': {
                    'currency': 'inr',
                    'product_data': {'name': 'Shipping Charge'},
                    'unit_amount': 5000,  # ₹50
                },
                'quantity': 1,
            })

        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            customer_email=request.user.email,
            success_url=request.build_absolute_uri('/payments/stripe/success/?session_id={CHECKOUT_SESSION_ID}'),
            cancel_url=request.build_absolute_uri('/orders/failed/'),
            metadata={
                'user_id': str(request.user.id),
            }
        )
        return redirect(session.url, code=303)

    except Exception as e:
        messages.error(request, f'Could not initiate Stripe payment: {str(e)}')
        return redirect('orders:checkout')


@login_required
def stripe_success(request):
    session_id = request.GET.get('session_id')
    if not session_id:
        return redirect('store:home')

    try:
        session = stripe.checkout.Session.retrieve(session_id)
        if session.payment_status == 'paid':
            shipping_data = request.session.pop('pending_shipping', {})
            order = _create_order_from_cart(request, 'stripe', shipping_data)
            order.payment_status = True
            order.status = 'confirmed'
            order.stripe_session_id = session_id
            order.save()
            return redirect('orders:order_success', order_id=order.id)
        else:
            messages.error(request, 'Payment not completed.')
            return redirect('orders:order_failed')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
        return redirect('orders:order_failed')


# ─────────────────────────── CASH ON DELIVERY ───────────────────────────

@login_required
@require_POST
def cod_order(request):
    try:
        shipping_data = {
            'name': request.POST.get('shipping_name'),
            'phone': request.POST.get('shipping_phone'),
            'address': request.POST.get('shipping_address'),
            'city': request.POST.get('shipping_city'),
            'state': request.POST.get('shipping_state'),
            'pincode': request.POST.get('shipping_pincode'),
        }
        order = _create_order_from_cart(request, 'cod', shipping_data)
        order.payment_status = False  # Will be collected on delivery
        order.status = 'confirmed'
        order.save()
        messages.success(request, 'Order placed successfully! Pay on delivery.')
        return redirect('orders:order_success', order_id=order.id)
    except Exception as e:
        messages.error(request, f'Could not place order: {str(e)}')
        return redirect('orders:checkout')
