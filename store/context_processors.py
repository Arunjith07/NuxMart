"""
store/context_processors.py
Makes cart count and categories available in all templates
"""

from .models import Category, Cart


def cart_count(request):
    count = 0
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            count = cart.get_item_count()
        except Cart.DoesNotExist:
            count = 0
    return {'cart_count': count}


def categories_list(request):
    categories = Category.objects.filter(
        is_active=True, parent=None
    ).prefetch_related('children').order_by('order'),
    return {'all_categories': categories}


