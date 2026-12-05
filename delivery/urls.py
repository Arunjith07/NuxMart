from django.urls import path
from . import views
from . import api_views

app_name = 'delivery'

urlpatterns = [
    path('dashboard/', views.delivery_dashboard, name='dashboard'),
    path('pickup/<int:order_id>/', views.pickup_order, name='pickup'),
    path('deliver/<int:order_id>/', views.deliver_order, name='deliver'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/mark-paid/', views.mark_paid, name='mark_paid'),
    path('api/orders/', api_views.DeliveryOrdersView.as_view()),
    path('api/orders/<int:order_id>/pickup/', api_views.MarkPickedUpView.as_view()),
    path('api/orders/<int:order_id>/deliver/', api_views.MarkDeliveredView.as_view()),
]