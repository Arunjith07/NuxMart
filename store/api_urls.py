from django.urls import path
from . import api_views

app_name = 'api_store'

urlpatterns = [
    path('home/', api_views.HomeDataView.as_view(), name='home_data'),
    path('products/', api_views.ProductListView.as_view(), name='product_list'),
    path('products/<slug:slug>/', api_views.ProductDetailView.as_view(), name='product_detail'),
    path('categories/', api_views.CategoryListView.as_view(), name='category_list'),
    path('featured/', api_views.FeaturedProductView.as_view(), name='featured'),
    path('cart/', api_views.CartView.as_view(), name='cart'),
    path('cart/add/<int:product_id>/', api_views.AddToCartView.as_view(), name='add_to_cart'),
    path('cart/update/<int:item_id>/', api_views.UpdateCartItemView.as_view(), name='update_cart_item'),
    path('cart/remove/<int:item_id>/', api_views.RemoveCartItemView.as_view(), name='remove_cart_item'),
    path('cart/clear/', api_views.ClearCartView.as_view(), name='clear_cart'),
]