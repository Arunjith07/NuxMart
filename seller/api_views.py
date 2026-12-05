from rest_framework.generics import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from orders.models import Order, OrderItem


class SellerOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.user_type != 'seller':
            return Response({'error': 'Seller only'}, status=403)

        items = OrderItem.objects.filter(
            seller=request.user
        ).select_related('order', 'order__user', 'product').order_by('-order__created_at')

        data = [{
            'order_id': i.order.id,
            'order_number': i.order.order_number,
            'status': i.order.status,
            'payment_status': i.order.payment_status,
            'payment_method': i.order.payment_method,
            'customer_name': i.order.user.get_full_name() or i.order.user.username,
            'customer_city': i.order.shipping_city,
            'product_name': i.product_name,
            'quantity': i.quantity,
            'price': float(i.price),
            'subtotal': float(i.price * i.quantity),
            'created_at': i.order.created_at.isoformat(),
        } for i in items]
        return Response(data)


class UpdateOrderStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        if request.user.user_type != 'seller':
            return Response({'error': 'Seller only'}, status=403)

        order = get_object_or_404(Order, id=order_id)
        if not OrderItem.objects.filter(order=order, seller=request.user).exists():
            return Response({'error': 'Not authorized'}, status=403)

        new_status = request.data.get('status')
        allowed = ['confirmed', 'shipped', 'delivered']
        if new_status not in allowed:
            return Response({'error': 'Invalid status'}, status=400)

        order.status = new_status
        order.save()
        return Response({'success': True, 'status': new_status})