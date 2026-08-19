"""
accounts/decorators.py
Custom access control decorators for different user types
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test

def seller_required(view_func):
    """Only approved B2B sellers can access"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Please log in to access seller portal.')
            return redirect('accounts:login')
        if request.user.user_type != 'seller':
            messages.error(request, 'This area is for sellers only.')
            return redirect('store:home')
        if not request.user.is_approved:
            return redirect('accounts:seller_pending')
        return view_func(request, *args, **kwargs)
    return wrapper


def customer_required(view_func):
    """Only logged-in customers can access"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Please log in to continue.')
            return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    return wrapper


def unauthenticated_required(view_func):
    """Redirect already-logged-in users away from login/register pages"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('store:home')
        return view_func(request, *args, **kwargs)
    return wrapper
def delivery_required(view_func):
    decorated = user_passes_test(
        lambda u: u.is_authenticated and u.user_type == 'delivery',
        login_url='/accounts/login/'
    )(view_func)
    return decorated
