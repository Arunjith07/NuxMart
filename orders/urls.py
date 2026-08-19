"""
orders/urls.py
"""

from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/<int:order_id>/', views.order_success, name='order_success'),
    path('failed/', views.order_failed, name='order_failed'),
    path('my-orders/', views.order_list, name='order_list'),
    path('my-orders/<str:order_number>/', views.order_detail, name='order_detail'),
    path('cancel/<str:order_number>/', views.cancel_order, name='cancel_order'),
    path('invoice/<int:order_id>/', views.invoice_view, name='invoice'),
    path('return/<int:item_id>/', views.request_return, name='request_return'),
]
