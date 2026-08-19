"""
accounts/views.py
Phase 3 - All authentication views: register, login, logout, profile
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages
from .models import CustomUser, UserAddress
from .forms import (CustomerRegisterForm, SellerRegisterForm,
                    CustomLoginForm, UserProfileForm, AddressForm)
from .decorators import unauthenticated_required
from seller.models import SellerProfile
from .forms import DeliveryRegistrationForm


@unauthenticated_required
def customer_register(request):
    if request.method == 'POST':
        form = CustomerRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.user_type = 'customer'
            user.is_approved = True
            user.save()
            login(request, user)
            messages.success(request, f'Welcome {user.first_name}! Your account has been created.')
            return redirect('store:home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomerRegisterForm()
    return render(request, 'accounts/register_customer.html', {'form': form, 'type':'customer'})


@unauthenticated_required
def seller_register(request):
    if request.method == 'POST':
        form = SellerRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.user_type = 'seller'
            user.is_approved = False  # Admin must approve
            user.save()
            messages.success(
                request,
                'Application submitted! Our team will review and approve your seller account within 24 hours.'
            )
            return redirect('accounts:seller_pending')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SellerRegisterForm()
    return render(request, 'accounts/register_seller.html', {'form': form, 'type':'seller'})


@unauthenticated_required
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, 'Your account has been deactivated.')
                return redirect('accounts:login')
            if not user.is_approved:
                messages.warning(
                    request,
                    'Your seller account is pending admin approval.'
                )
                return redirect('accounts:seller_pending')

            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')

            # Redirect based on user type
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            if user.user_type == 'seller':
                return redirect('seller:dashboard')
            if user.user_type == 'delivery':              # 👈 new
                return redirect('delivery:dashboard')
            if user.is_staff or user.user_type == 'admin':
                return redirect('admin:index')
            return redirect('store:home')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    return render(request, 'accounts/login.html')


def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('store:home')


def seller_pending(request):
    return render(request, 'accounts/seller_pending.html')


@login_required
def profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
        else:
            # Show each field error clearly
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field.replace("_", " ").title()}: {error}')
    else:
        form = UserProfileForm(instance=request.user)

    addresses = request.user.addresses.all()
    from orders.models import Order
    orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(request, 'accounts/profile.html', {
        'form': form,
        'addresses': addresses,
        'orders': orders
    })


@login_required
def add_address(request):
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            if address.is_default:
                UserAddress.objects.filter(user=request.user).update(is_default=False)
            address.save()
            messages.success(request, 'Address added successfully!')
            return redirect('accounts:profile')
    else:
        form = AddressForm()
    return render(request, 'accounts/add_address.html', {'form': form})


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully!')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form, })
def delivery_register(request):
    if request.method == 'POST':
        form = DeliveryRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Delivery account created! You can now log in.')
            return redirect('accounts:login')
    else:
        form = DeliveryRegistrationForm()
    return render(request, 'accounts/register_delivery.html', {'form': form, 'type': 'delivery',
    })