"""
accounts/urls.py
"""

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from . import api_views as account_api
app_name = 'accounts'

urlpatterns = [
    path('register/', views.customer_register, name='register'),
    path('register/seller/', views.seller_register, name='seller_register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('seller/pending/', views.seller_pending, name='seller_pending'),
    path('profile/', views.profile, name='profile'),
    path('profile/address/add/', views.add_address, name='add_address'),
    path('profile/password/', views.change_password, name='change_password'),
    path('register/delivery/', views.delivery_register, name='delivery_register'),
    path('register/customer/', views.customer_register, name='customer_register'),

    # Password Reset (built-in Django views)
    path('password-reset/',
         auth_views.PasswordResetView.as_view(
             template_name='accounts/password_reset.html',
             email_template_name='accounts/password_reset_email.html',
             subject_template_name='accounts/password_reset_subject.txt',
         ),
         name='password_reset'),
    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(
             template_name='accounts/password_reset_done.html'
         ),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='accounts/password_reset_confirm.html'
         ),
         name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='accounts/password_reset_complete.html'
         ),
         name='password_reset_complete'),
    path('api/addresses/', account_api.AddressListCreateView.as_view()),
    path('api/addresses/<int:address_id>/', account_api.AddressDetailView.as_view()),
]
