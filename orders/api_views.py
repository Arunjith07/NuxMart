from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import uuid

from store.models import Cart, CartItem
from .models import Order, OrderItem
from accounts.models import UserAddress

class MyOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        data = [{
            'id': o.id,
            'order_number': o.order_number,
            'status': o.status,
            'status_display': o.get_status_display(),
            'total': float(o.total_amount),
            'payment_method': o.payment_method,
            'payment_status': o.payment_status,
            'items_count': o.items.count(),
            'created_at': o.created_at.isoformat(),
        } for o in orders]
        return Response(data)


class OrderTrackView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        # Customer sees their own; seller/delivery/admin see all
        if request.user.user_type == 'customer':
            order = get_object_or_404(Order, id=order_id, user=request.user)
        else:
            order = get_object_or_404(Order, id=order_id)

        # Build timeline steps
        steps = []

        steps.append({
            'label': 'Order Placed',
            'time': order.created_at.isoformat(),
            'done': True,
            'icon': 'checkmark-circle',
        })

        if order.status in ['confirmed', 'processing', 'shipped', 'out_for_delivery', 'delivered']:
            steps.append({
                'label': 'Order Confirmed',
                'time': order.updated_at.isoformat() if order.status != 'pending' else None,
                'done': True,
                'icon': 'checkmark-circle',
            })

        if order.status in ['shipped', 'out_for_delivery', 'delivered']:
            steps.append({
                'label': 'Picked Up / Shipped',
                'time': order.picked_up_at.isoformat() if order.picked_up_at else None,
                'done': True,
                'icon': 'checkmark-circle',
            })

        if order.status in ['out_for_delivery', 'delivered']:
            steps.append({
                'label': 'Out for Delivery',
                'time': order.picked_up_at.isoformat() if order.picked_up_at else None,
                'done': True,
                'icon': 'bicycle',
            })

        if order.status == 'delivered':
            steps.append({
                'label': 'Delivered',
                'time': order.delivered_at.isoformat() if order.delivered_at else None,
                'done': True,
                'icon': 'checkmark-done-circle',
            })
        else:
            steps.append({
                'label': 'Delivered',
                'time': None,
                'done': False,
                'icon': 'ellipse-outline',
            })

        # Delivery person info
        delivery_info = None
        if order.assigned_delivery_person:
            dp = order.assigned_delivery_person
            delivery_info = {
                'name': dp.get_full_name() or dp.username,
                'phone': dp.phone or '',
                'vehicle_number': dp.vehicle_number or '',
                'vehicle_type': dp.vehicle_type or '',
            }

        # Items
        items = [{
            'id': i.id,
            'product_name': i.product_name or (i.product.name if i.product else 'Item'),
            'quantity': i.quantity,
            'price': float(i.price),
            'subtotal': float(i.price * i.quantity),
        } for i in order.items.all()]

        return Response({
            'id': order.id,
            'order_number': order.order_number,
            'status': order.status,
            'status_display': order.get_status_display(),
            'payment_method': order.payment_method,
            'payment_status': order.payment_status,
            'total': float(order.total_amount),
            'created_at': order.created_at.isoformat(),
            'shipping_name': order.shipping_name,
            'shipping_address': f"{order.shipping_address}, {order.shipping_city} - {order.shipping_pincode}",
            'shipping_phone': order.shipping_phone,
            'steps': steps,
            'delivery_person': delivery_info,
            'items': items,
        })
class DeliverySlotsView(APIView):
    """Return available delivery slots starting 24 hours from now."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        now = timezone.now()
        start = now + timedelta(hours=24)   # earliest: 24 hours from now

        slots = []
        # Generate next 3 days × 3 slots each (morning, afternoon, evening)
        windows = [
            ('10:00 AM', '12:00 PM'),
            ('02:00 PM', '04:00 PM'),
            ('06:00 PM', '08:00 PM'),
        ]

        for day_offset in range(3):
            day = start.date() + timedelta(days=day_offset)
            for start_t, end_t in windows:
                slots.append({
                    'id': f"{day}_{start_t}",
                    'date': day.strftime('%a, %d %b'),
                    'date_iso': day.isoformat(),
                    'start': start_t,
                    'end': end_t,
                    'label': f"{day.strftime('%a, %d %b')} · {start_t} – {end_t}",
                })
        return Response(slots)


class PlaceOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            address_id = data.get('address_id')
            payment_method = data.get('payment_method', 'cod')
            slot_label = data.get('slot_label', '')

            # Validate address
            if not address_id:
                return Response(
                    {'error': 'Please select a delivery address.'},
                    status=400,
                )
            address = get_object_or_404(
                UserAddress, id=address_id, user=request.user
            )

            # Validate cart
            cart, _ = Cart.objects.get_or_create(user=request.user)
            items = cart.items.select_related('product', 'seller_listing').all()
            if not items.exists():
                return Response({'error': 'Cart is empty.'}, status=400)

            # Compute totals
            subtotal = Decimal('0.00')
            for item in items:
                subtotal += item.subtotal()

            SHIPPING_FEE = Decimal('42.00')
            DELIVERY_CHARGE = Decimal('42.00')
            FREE_THRESHOLD = Decimal('500.00')

            if subtotal >= FREE_THRESHOLD:
                shipping_fee = SHIPPING_FEE
                delivery_charge = Decimal('0.00')
            else:
                shipping_fee = Decimal('0.00')
                delivery_charge = DELIVERY_CHARGE

            grand_total = subtotal + shipping_fee + delivery_charge

            # Create order
            order = Order.objects.create(
                order_number=f"ORD{uuid.uuid4().hex[:8].upper()}",
                user=request.user,
                status='pending',
                subtotal=subtotal,
                shipping_charge=shipping_fee + delivery_charge,
                total_amount=grand_total,
                shipping_name=address.full_name,
                shipping_phone=address.phone,
                shipping_address=f"{address.address_line1} {address.address_line2}".strip(),
                shipping_city=address.city,
                shipping_state=address.state,
                shipping_pincode=address.pincode,
                payment_method=payment_method,
                payment_status=(payment_method in ['razorpay', 'stripe']),
                notes=f"Slot: {slot_label}",
            )

            # Create order items — assigns seller for each product
            for cart_item in items:
                seller = None
                if cart_item.seller_listing:
                    seller = cart_item.seller_listing.seller
                elif cart_item.product.seller:
                    seller = cart_item.product.seller

                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    seller=seller,
                    product_name=cart_item.product.name,
                    product_sku=cart_item.product.sku if hasattr(cart_item.product, 'sku') else '',
                    quantity=cart_item.quantity,
                    price=cart_item.unit_price(),
                )

                # Reduce stock
                if cart_item.seller_listing:
                    cart_item.seller_listing.stock -= cart_item.quantity
                    cart_item.seller_listing.save()
                else:
                    cart_item.product.stock -= cart_item.quantity
                    cart_item.product.save()

            # Clear cart
            cart.items.all().delete()

            return Response({
                'success': True,
                'order_id': order.id,
                'order_number': order.order_number,
                'total': float(grand_total),
            }, status=201)

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=500)