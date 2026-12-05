"""
seller/urls.py
"""

from django.urls import path

from seller import api_views
from . import views

app_name = 'seller'

urlpatterns = [
    path('', views.seller_dashboard, name='dashboard'),
    path('profile/', views.seller_profile_view, name='profile'),
    path('products/', views.seller_products, name='products'),
    path('products/upload/', views.upload_product, name='upload_product'),
    path('products/edit/<int:pk>/', views.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', views.delete_product, name='delete_product'),
    path('products/image/delete/<int:image_id>/', views.delete_product_image, name='delete_image'),
    path('orders/', views.seller_orders, name='orders'),
    path('earnings/', views.seller_earnings, name='earnings'),
    path('order/<int:order_id>/status/', views.update_order_status, name='update_order_status'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),  # new
    path('order/<int:order_id>/accept/', views.accept_order, name='accept_order'),  # new
    path('order/<int:order_id>/reject/', views.reject_order, name='reject_order'),#new
    path('returns/', views.return_requests, name='return_requests'),
    path('return/<int:return_id>/', views.handle_return, name='handle_return'),
    path('api/orders/', api_views.SellerOrdersView.as_view()),
    path('api/orders/<int:order_id>/status/', api_views.UpdateOrderStatusView.as_view()),

]
