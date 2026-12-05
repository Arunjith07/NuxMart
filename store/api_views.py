from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Q, Avg
from .models import Product, Category, Cart, CartItem, Wishlist, SellerProduct
from .api_serializers import ProductSerializer, CategorySerializer, ReviewSerializer
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.conf import settings

class ProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Product.objects.filter(is_active=True, is_approved=True)
        category = self.request.query_params.get('category')
        search = self.request.query_params.get('q')
        if category:
            qs = qs.filter(category__slug=category)
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search))
        return qs.order_by('-created_at')


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True, is_approved=True)
    serializer_class = ProductSerializer
    lookup_field = 'slug'
    permission_classes = [permissions.AllowAny]


class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.filter(is_active=True, parent=None)
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]


class FeaturedProductView(generics.ListAPIView):
    queryset = Product.objects.filter(is_active=True, is_approved=True, is_featured=True)[:10]
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]


# ─── Cart APIs ──────────────────────────────
class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        items = cart.items.select_related('product', 'seller_listing').all()
        data = []
        for item in items:
            data.append({
                'id': item.id,
                'product': {
                    'id': item.product.id,
                    'name': item.product.name,
                    'image': request.build_absolute_uri(item.product.image.url)
                    if item.product.image else None,
                    'price': float(item.product.price),
                },
                'quantity': item.quantity,
                'price': float(item.unit_price()),
                'subtotal': float(item.subtotal()),
                'stock': item.seller_listing.stock if item.seller_listing
                else item.product.stock,
            })

        return Response({
            'items': data,
            'item_count': len(data),
            'total': float(cart.get_total()),
        })

'''class AddToCartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, product_id):
        product =  get_object_or_404(id=product_id, is_active=True)
        quantity = int(request.data.get('quantity', 1))
        seller_listing_id = request.data.get('seller_listing_id')
        seller_listing = None
        if seller_listing_id:
            try:
                seller_listing = SellerProduct.objects.get(
                    id=seller_listing_id, product=product,
                    is_active=True, stock__gt=0,
                )
            except SellerProduct.DoesNotExist:
                return Response({'error': 'Seller not available'},
                                status=status.HTTP_400_BAD_REQUEST)
        else:
            available = product.get_available_sellers()
            seller_listing = available.first() if available else None

        # Stock validation
        max_stock = seller_listing.stock if seller_listing else product.stock
        if quantity > max_stock:
            quantity = max_stock

        if quantity <= 0:
            return Response({'error': 'Out of stock'},
                            status=status.HTTP_400_BAD_REQUEST)

        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(
            cart=cart, product=product, seller_listing=seller_listing,
            defaults={'quantity': quantity}
        )
        if not created:
            item.quantity += quantity
            if item.quantity > max_stock:
                item.quantity = max_stock
            item.save()

        return Response({
            'success': True,
            'cart_count': cart.get_item_count(),
            'message': f'{product.name} added',
        })'''

class AddToCartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, product_id):
        try:
            product = get_object_or_404(
                Product, id=product_id, is_active=True, is_approved=True
            )
            quantity = int(request.data.get('quantity', 1))
            seller_listing = product.get_available_sellers().first()

            if seller_listing:
                max_stock = seller_listing.stock
            else:
                max_stock = product.stock

            if max_stock <= 0:
                return Response({'error': 'Out of stock'}, status=400)

            if quantity > max_stock:
                quantity = max_stock

            cart, _ = Cart.objects.get_or_create(user=request.user)

            lookup = {'cart': cart, 'product': product}
            if seller_listing:
                lookup['seller_listing'] = seller_listing
            else:
                lookup['seller_listing__isnull'] = True

            item, created = CartItem.objects.get_or_create(
                **lookup, defaults={'quantity': quantity}
            )
            if not created:
                item.quantity += quantity
                if item.quantity > max_stock:
                    item.quantity = max_stock
                item.save()

            return Response({
                'success': True,
                'cart_count': cart.get_item_count(),
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'error': str(e),
                'type': type(e).__name__,
            }, status=500)
'''cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if created:
            item.quantity = quantity
        else:
            item.quantity += quantity
        item.save()
        return Response({'success': True, 'cart_count': cart.get_item_count()})'''

class HomeDataView(APIView):
    """Single endpoint that returns everything the home screen needs."""
    permission_classes = [AllowAny]

    def get(self, request):
        # Featured products
        featured = Product.objects.filter(
            is_active=True, is_approved=True, is_featured=True
        )[:10]

        # New arrivals
        new_arrivals = Product.objects.filter(
            is_active=True, is_approved=True
        ).order_by('-created_at')[:10]

        # Top-rated products
        top_rated = Product.objects.filter(
            is_active=True, is_approved=True
        ).annotate(avg_rating=Avg('reviews__rating')).filter(
            avg_rating__gte=4
        ).order_by('-avg_rating')[:10]

        # Categories (parent only for home grid)
        categories = Category.objects.filter(
            is_active=True, parent=None
        ).order_by('order', 'name')[:8]

        # Active promotions (you can hardcode or create a Promotion model)
        promotions = [
            {
                'id': 1,
                'title': 'Mega Sale',
                'subtitle': 'Up to 50% OFF',
                'image': 'https://images.unsplash.com/photo-1607083206968-13611e3d76db?w=800',
                'cta_text': 'Shop Now',
                'cta_link': '/products',
                'bg_color': '#008080',
            },
            {
                'id': 2,
                'title': 'New Arrivals',
                'subtitle': 'Fresh Stock Just Landed',
                'image': 'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=800',
                'cta_text': 'Explore',
                'cta_link': '/products?sort=newest',
                'bg_color': '#D4AF37',
            },
            {
                'id': 3,
                'title': 'Free Delivery',
                'subtitle': 'On orders above ₹500',
                'image': 'https://images.unsplash.com/photo-1566576912321-d58ddd7a6088?w=800',
                'cta_text': 'Order Now',
                'cta_link': '/products',
                'bg_color': '#2C3E50',
            },
        ]

        return Response({
            'promotions': promotions,
            'categories': CategorySerializer(categories, many=True).data,
            'featured': ProductSerializer(featured, many=True).data,
            'new_arrivals': ProductSerializer(new_arrivals, many=True).data,
            'top_rated': ProductSerializer(top_rated, many=True).data,
        })
class UpdateCartItemView(APIView):
    """Update quantity of a cart item (increase/decrease/set)."""
    permission_classes = [IsAuthenticated]

    def post(self, request, item_id):
        item = get_object_or_404(
            CartItem, id=item_id, cart__user=request.user
        )
        action = request.data.get('action')       # 'increase' | 'decrease' | 'set'
        quantity = request.data.get('quantity')   # used with 'set'

        max_stock = item.seller_listing.stock if item.seller_listing else item.product.stock

        if action == 'increase':
            if item.quantity >= max_stock:
                return Response({
                    'error': f'Only {max_stock} in stock',
                    'current_quantity': item.quantity,
                }, status=status.HTTP_400_BAD_REQUEST)
            item.quantity += 1
            item.save()

        elif action == 'decrease':
            if item.quantity <= 1:
                item.delete()
                return Response({'success': True, 'removed': True})
            item.quantity -= 1
            item.save()

        elif action == 'set' and quantity is not None:
            quantity = int(quantity)
            if quantity <= 0:
                item.delete()
                return Response({'success': True, 'removed': True})
            if quantity > max_stock:
                quantity = max_stock
            item.quantity = quantity
            item.save()

        else:
            return Response({'error': 'Invalid action'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Return updated cart
        cart = item.cart
        return Response({
            'success': True,
            'item_quantity': item.quantity if item.pk else 0,
            'cart_count': cart.get_item_count(),
            'total': float(cart.get_total()),
        })


class RemoveCartItemView(APIView):
    """Remove an item from cart."""
    permission_classes = [IsAuthenticated]

    def post(self, request, item_id):
        item = get_object_or_404(
            CartItem, id=item_id, cart__user=request.user
        )
        cart = item.cart
        item.delete()
        return Response({
            'success': True,
            'cart_count': cart.get_item_count(),
            'total': float(cart.get_total()),
        })


class ClearCartView(APIView):
    """Clear entire cart."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        return Response({'success': True})