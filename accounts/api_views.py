from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import CustomUser
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import UserAddress
class RegisterAPI(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        phone = request.data.get('phone', '')
        user_type = request.data.get('user_type', 'customer')

        if CustomUser.objects.filter(username=username).exists():
            return Response({'error': 'Username taken'}, status=400)

        user = CustomUser.objects.create_user(
            username=username, email=email, password=password,
            phone=phone, user_type=user_type
        )
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': {'id': user.id, 'username': user.username, 'user_type': user.user_type},
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })


class LoginAPI(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if not user:
            return Response({'error': 'Invalid credentials'}, status=401)
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': {'id': user.id, 'username': user.username, 'user_type': user.user_type},
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })
class AddressListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        addresses = request.user.addresses.all()
        data = [{
            'id': a.id,
            'label': a.label,
            'full_name': a.full_name,
            'phone': a.phone,
            'address_line1': a.address_line1,
            'address_line2': a.address_line2,
            'city': a.city,
            'state': a.state,
            'pincode': a.pincode,
            'is_default': a.is_default,
        } for a in addresses]
        return Response(data)

    def post(self, request):
        data = request.data
        if data.get('is_default'):
            request.user.addresses.update(is_default=False)

        address = UserAddress.objects.create(
            user=request.user,
            label=data.get('label', 'Home'),
            full_name=data.get('full_name', ''),
            phone=data.get('phone', ''),
            address_line1=data.get('address_line1', ''),
            address_line2=data.get('address_line2', ''),
            city=data.get('city', ''),
            state=data.get('state', ''),
            pincode=data.get('pincode', ''),
            is_default=data.get('is_default', False),
        )
        return Response({'id': address.id, 'success': True}, status=201)


class AddressDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, address_id):
        address = get_object_or_404(
            UserAddress, id=address_id, user=request.user
        )
        data = request.data
        if data.get('is_default'):
            request.user.addresses.update(is_default=False)

        address.label = data.get('label', address.label)
        address.full_name = data.get('full_name', address.full_name)
        address.phone = data.get('phone', address.phone)
        address.address_line1 = data.get('address_line1', address.address_line1)
        address.address_line2 = data.get('address_line2', address.address_line2)
        address.city = data.get('city', address.city)
        address.state = data.get('state', address.state)
        address.pincode = data.get('pincode', address.pincode)
        address.is_default = data.get('is_default', address.is_default)
        address.save()
        return Response({'success': True})

    def delete(self, request, address_id):
        address = get_object_or_404(
            UserAddress, id=address_id, user=request.user
        )
        address.delete()
        return Response({'success': True})