from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from orders.models import Order


class DeliveryOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.user_type != 'delivery':
            return Response({'error': 'Delivery only'}, status=403)

        orders = Order.objects.filter(
            assigned_delivery_person=request.user
        ).exclude(status='cancelled').order_by('-created_at')

        data = [{
            'id': o.id,
            'order_number': o.order_number,
            'status': o.status,
            'customer_name': o.shipping_name,
            'customer_address': f"{o.shipping_address}, {o.shipping_city}",
            'customer_phone': o.shipping_phone,
            'payment_method': o.payment_method,
            'payment_status': o.payment_status,
            'picked_up_at': o.picked_up_at.isoformat() if o.picked_up_at else None,
            'delivered_at': o.delivered_at.isoformat() if o.delivered_at else None,
        } for o in orders]
        return Response(data)


class MarkPickedUpView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(
            Order, id=order_id, assigned_delivery_person=request.user
        )
        order.status = 'out_for_delivery'
        order.picked_up_at = timezone.now()
        order.save()
        return Response({'success': True})


class MarkDeliveredView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(
            Order, id=order_id, assigned_delivery_person=request.user
        )
        order.status = 'delivered'
        order.delivered_at = timezone.now()

        # If COD, mark paid
        if order.payment_method == 'cod':
            order.payment_status = True

        order.save()
        return Response({'success': True})