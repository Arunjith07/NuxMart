"""
Main URL Configuration - ecommerce/urls.py
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.api_views import RegisterAPI, LoginAPI
from rest_framework_simplejwt.views import TokenRefreshView
from accounts.api_views import AddressListCreateView, AddressDetailView

admin.site.site_header = "ShopHub Admin"
admin.site.site_title = "ShopHub Admin Portal"
admin.site.index_title = "Welcome to ShopHub Administration"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('store.urls', namespace='store')),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('orders/', include('orders.urls', namespace='orders')),
    path('seller/', include('seller.urls', namespace='seller')),
    path('payments/', include('payments.urls', namespace='payments')),
    path('delivery/', include('delivery.urls')),
    path('api/store/', include('store.api_urls')),
    path('api/auth/register/', RegisterAPI.as_view()),
    path('api/auth/login/', LoginAPI.as_view()),
    path('api/token/refresh/', TokenRefreshView.as_view()),
    path('api/orders/', include('orders.urls')),
    path('api/addresses/', AddressListCreateView.as_view(), name='api_addresses'),
    path('api/addresses/<int:address_id>/', AddressDetailView.as_view(), name='api_address_detail'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
