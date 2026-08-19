"""
payments/urls.py
"""

from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # Razorpay
    path('razorpay/create/', views.create_razorpay_order, name='create_razorpay_order'),
    path('razorpay/callback/', views.razorpay_callback, name='razorpay_callback'),

    # Stripe
    path('stripe/checkout/', views.stripe_checkout, name='stripe_checkout'),
    path('stripe/success/', views.stripe_success, name='stripe_success'),

    # COD
    path('cod/', views.cod_order, name='cod_order'),
]
