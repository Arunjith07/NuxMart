# store/views.py
import random

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Avg
from django.http import JsonResponse

from ecommerce import settings
from .models import Product, Category, Cart, CartItem, Wishlist, ProductReview, SellerProduct
from .forms import ReviewForm


def home(request):
    featured = (
        Product.objects
        .filter(is_active=True, is_approved=True, is_featured=True)
        .select_related('category', 'seller')[:12]
    )
    new_arrivals = (
        Product.objects
        .filter(is_active=True, is_approved=True)
        .order_by('-created_at')[:12]
    )
    categories = (
        Category.objects
        .filter(is_active=True, parent=None)
        .prefetch_related('children')[:10]
    )
    return render(request, 'store/home.html', {
        'featured':     featured,
        'new_arrivals': new_arrivals,
        'categories':   categories,
    })


def product_list(request):
    """
    URL params:
      ?category=<slug>  → show all products in that parent + its children
      ?sub=<slug>       → show only that ONE subcategory's products
      ?q=<term>         → search
    """

    category_slug    = request.GET.get('category', '').strip()
    subcategory_slug = request.GET.get('sub',      '').strip()
    query            = request.GET.get('q',        '').strip()
    min_price        = request.GET.get('min_price','').strip()
    max_price        = request.GET.get('max_price','').strip()
    sort             = request.GET.get('sort',     '').strip() or 'newest'

    # Start with ALL approved products
    products = (
        Product.objects
        .filter(is_active=True, is_approved=True)
        .select_related('category', 'seller')
    )

    selected_category    = None
    selected_subcategory = None

    # ── ?sub=<slug>  e.g. ?sub=fruits ──────────────────────────
    # This filters to ONLY the clicked subcategory's products
    if subcategory_slug:
        try:
            selected_subcategory = Category.objects.get(
                slug=subcategory_slug,
                is_active=True
            )
            selected_category = selected_subcategory.parent
            # KEY LINE: filter products to ONLY this subcategory
            products = products.filter(category=selected_subcategory)
        except Category.DoesNotExist:
            # Slug not found → show empty with message
            products = products.none()

    # ── ?category=<slug>  e.g. ?category=fresh-produce ─────────
    # This shows products from the parent AND all its children
    elif category_slug:
        try:
            cat = Category.objects.get(slug=category_slug, is_active=True)
            if cat.parent is None:
                selected_category = cat
                child_ids = list(
                    cat.children.filter(is_active=True)
                    .values_list('id', flat=True)
                )
                all_ids = [cat.id] + child_ids
                products = products.filter(category__id__in=all_ids)
            else:
                # It's actually a child slug passed via category=
                selected_subcategory = cat
                selected_category    = cat.parent
                products = products.filter(category=cat)
        except Category.DoesNotExist:
            products = products.none()

    # ── ?q=<search term> ────────────────────────────────────────
    if query:
        products = products.filter(
            Q(name__icontains=query)        |
            Q(description__icontains=query) |
            Q(brand__icontains=query)       |
            Q(category__name__icontains=query)
        )

    # ── Price range ──────────────────────────────────────────────
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass

    # ── Sort ─────────────────────────────────────────────────────
    sort_map = {
        'price_asc':  'price',
        'price_desc': '-price',
        'newest':     '-created_at',
        'popular':    '-views_count',
        'name':       'name',
    }
    products = products.order_by(sort_map.get(sort, '-created_at'))

    # ── Paginate: 24 = 4 rows × 6 cols ──────────────────────────
    paginator = Paginator(products, 24)
    page_obj  = paginator.get_page(request.GET.get('page', 1))

    # Subcategory chip list (shown when a parent is selected)
    subcategories = []
    if selected_category and selected_category.parent is None:
        subcategories = list(
            selected_category.children
            .filter(is_active=True)
            .order_by('order', 'name')
        )

    return render(request, 'store/product_list.html', {
        'page_obj':             page_obj,
        'selected_category':    selected_category,
        'selected_subcategory': selected_subcategory,
        'subcategories':        subcategories,
        'query':                query,
        'sort':                 sort,
        'min_price':            min_price,
        'max_price':            max_price,
    })


def product_detail(request, slug):
    product = get_object_or_404(
        Product, slug=slug, is_active=True, is_approved=True
    )
    Product.objects.filter(pk=product.pk).update(
        views_count=product.views_count + 1
    )

    product.refresh_from_db()
    available_sellers = product.get_available_sellers()
    cheapest = available_sellers.first()
    related = (
        Product.objects
        .filter(category=product.category, is_active=True, is_approved=True)
        .exclude(id=product.id)[:6]
    )
    reviews    = product.reviews.filter(is_approved=True)
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

    in_wishlist = review_form = user_review = None
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(
            user=request.user, product=product
        ).exists()
        user_review = reviews.filter(user=request.user).first()
        if not user_review:
            review_form = ReviewForm()

    if request.method == 'POST' and request.user.is_authenticated:
        form = ReviewForm(request.POST)
        if form.is_valid():
            rev         = form.save(commit=False)
            rev.product = product
            rev.user    = request.user
            rev.save()
            messages.success(request, 'Review submitted!')
            return redirect('store:product_detail', slug=slug)

    return render(request, 'store/product_detail.html', {
        'product':      product,
        'available_sellers': available_sellers,
        'cheapest': cheapest,
        'related':      related,
        'reviews':      reviews,
        'avg_rating':   round(avg_rating, 1),
        'review_count': reviews.count(),
        'in_wishlist':  in_wishlist,
        'review_form':  review_form,
        'user_review':  user_review,
    })



'''def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    if not product.is_in_stock():
        messages.error(request, 'Sorry, this product is out of stock.')
        return redirect('store:product_detail', slug=product.slug)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    quantity = int(request.POST.get('quantity', 1))
    if created:
        item.quantity = quantity
    else:
        item.quantity += quantity
    if item.quantity > product.stock:
        item.quantity = product.stock
        messages.warning(request, f'Only {product.stock} units available.')
    item.save()

    if request.POST.get('buy_now') == '1':
        return redirect('orders:checkout')

    messages.success(request, f'"{product.name}" added to cart!')
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})
    return redirect('store:cart')'''

@login_required
def add_to_cart(request, product_id):
    """
    POST params:
      quantity          — how many
      seller_listing_id — which seller the customer chose (optional)
                          if not provided, randomly pick from available sellers
      buy_now           — if '1', skip cart and go to checkout
    """
    '''product = get_object_or_404(Product, id=product_id, is_active=True)

    # ── Resolve seller listing ────────────────────────────────
    seller_listing_id = request.POST.get('seller_listing_id', '').strip()
    seller_listing = None

    if seller_listing_id:
        # Customer explicitly chose a seller
        try:
            seller_listing = SellerProduct.objects.get(
                id=seller_listing_id,
                product=product,
                is_active=True,
                stock__gt=0
            )
        except SellerProduct.DoesNotExist:
            messages.error(request, 'Selected seller is no longer available.')
            return redirect('store:product_detail', slug=product.slug)
    else:
        # No seller chosen → randomly pick from available sellers
        available = list(product.get_available_sellers())
        if available:
            seller_listing = random.choice(available)
        else:
            messages.error(request, 'Sorry, this product is out of stock.')
            return redirect('store:product_detail', slug=product.slug)

    # ── Stock check ───────────────────────────────────────────
    quantity = int(request.POST.get('quantity', 1))

    if quantity > seller_listing.stock:
        quantity = seller_listing.stock
        messages.warning(
            request,
            f'Only {seller_listing.stock} units available from '
            f'"{seller_listing.get_shop_name()}".'
        )
        #change from deepseek
    if quantity <= 0:
        messages.error(request, 'Invalid quantity.')
        return redirect('store:product_detail', slug=product.slug)

    # ── Add to cart ───────────────────────────────────────────
    cart, _ = Cart.objects.get_or_create(user=request.user)

    # Cart allows same product from different sellers as separate items
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        seller_listing=seller_listing
    )

    if created:
        item.quantity = quantity
    else:
        item.quantity += quantity
        if item.quantity > seller_listing.stock:
            item.quantity = seller_listing.stock

    item.save()

    messages.success(
        request,
        f'"{product.name}" from {seller_listing.get_shop_name()} added to cart!'
    )

    if request.POST.get('buy_now') == '1':
        return redirect('orders:checkout')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})

    return redirect('store:cart')'''
    '''product = get_object_or_404(Product, id=product_id, is_active=True)
    if not product.is_in_stock():
        messages.error(request, 'Sorry, this product is out of stock.')
        return redirect('store:product_detail', slug=product.slug)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    quantity = int(request.POST.get('quantity', 1))
    if created:
        item.quantity = quantity
    else:
        item.quantity += quantity
    if item.quantity > product.stock:
        item.quantity = product.stock
        messages.warning(request, f'Only {product.stock} units available.')
    item.save()

    if request.POST.get('buy_now') == '1':
        return redirect('orders:checkout')

    messages.success(request, f'"{product.name}" added to cart!')
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})
    return redirect('store:cart')'''
    product = get_object_or_404(Product, id=product_id, is_active=True, is_approved=True)

    # ── Resolve seller listing ────────────────────────────────
    seller_listing_id = request.POST.get('seller_listing_id', '').strip()
    seller_listing = None

    # Check if SellerProduct records exist
    has_seller_listings = SellerProduct.objects.filter(
        product=product,
        is_active=True,
        stock__gt=0
    ).exists()

    if not has_seller_listings:
        # Fall back to direct product stock (like your working version)
        if product.stock <= 0:
            messages.error(request, 'Sorry, this product is out of stock.')
            return redirect('store:product_detail', slug=product.slug)

        quantity = int(request.POST.get('quantity', 1))
        if quantity > product.stock:
            quantity = product.stock
            messages.warning(request, f'Only {product.stock} units available.')

        if quantity <= 0:
            messages.error(request, 'Invalid quantity.')
            return redirect('store:product_detail', slug=product.slug)

        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'seller_listing': None, 'quantity': quantity}
        )

        if not created:
            item.quantity += quantity
            if item.quantity > product.stock:
                item.quantity = product.stock
            item.save()

        messages.success(request, f'"{product.name}" added to cart!')

        if request.POST.get('buy_now') == '1':
            return redirect('orders:checkout')

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})

        return redirect('store:cart')

    # ── Seller-based flow (when SellerProduct records exist) ──
    if seller_listing_id:
        try:
            seller_listing = SellerProduct.objects.get(
                id=seller_listing_id,
                product=product,
                is_active=True,
                stock__gt=0
            )
        except SellerProduct.DoesNotExist:
            messages.error(request, 'Selected seller is no longer available.')
            return redirect('store:product_detail', slug=product.slug)
    else:
        # No seller chosen → pick cheapest or random
        available = list(product.get_available_sellers())
        if available:
            seller_listing = available[0]  # Pick cheapest (already sorted by price)
        else:
            messages.error(request, 'Sorry, this product is out of stock.')
            return redirect('store:product_detail', slug=product.slug)

    # ── Stock check ───────────────────────────────────────────
    quantity = int(request.POST.get('quantity', 1))

    if quantity <= 0:
        messages.error(request, 'Invalid quantity.')
        return redirect('store:product_detail', slug=product.slug)

    if quantity > seller_listing.stock:
        quantity = seller_listing.stock
        messages.warning(
            request,
            f'Only {seller_listing.stock} units available from '
            f'"{seller_listing.get_shop_name()}".'
        )

    # ── Add to cart ───────────────────────────────────────────
    cart, _ = Cart.objects.get_or_create(user=request.user)

    # Check if item already exists in cart (same product, same seller)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        seller_listing=seller_listing,
        defaults={'quantity': quantity}
    )

    if not created:
        item.quantity += quantity
        if item.quantity > seller_listing.stock:
            item.quantity = seller_listing.stock
        item.save()

    messages.success(
        request,
        f'"{product.name}" from {seller_listing.get_shop_name()} added to cart!'
    )

    if request.POST.get('buy_now') == '1':
        return redirect('orders:checkout')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'cart_count': cart.get_item_count()})

    return redirect('store:cart')


@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items    = cart.items.select_related('product').all()
    total    = cart.get_total()
    shipping = 50 if total < 500 else 0
    #shipping = settings.DELIVERY_CHARGE if total > 0 else 0
    subtotal = cart.get_total()
    delivery_charge = settings.DELIVERY_CHARGE if subtotal < 500 else 0
    grand_total = subtotal + delivery_charge
    return render(request, 'store/cart.html', {
         'cart': cart,
        'items': items,
        'total': total,
        'shipping': shipping,
        'delivery_charge': delivery_charge,
        'grand_total': grand_total,
    })


@login_required
def update_cart(request, item_id):
    item   = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    action = request.POST.get('action')
    if action == 'increase':
        if item.quantity < item.product.stock:
            item.quantity += 1
            item.save()
    elif action == 'decrease':
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
        else:
            item.delete()
            messages.info(request, 'Item removed.')
            return redirect('store:cart')
    elif action == 'remove':
        item.delete()
        messages.info(request, 'Item removed.')
        return redirect('store:cart')
    return redirect('store:cart')


@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    obj, created = Wishlist.objects.get_or_create(
        user=request.user, product=product
    )
    if not created:
        obj.delete()
        messages.success(request, 'Removed from wishlist.')
    else:
        messages.success(request, 'Added to wishlist!')
    return redirect('store:product_detail', slug=product.slug)


@login_required
def wishlist(request):
    items = Wishlist.objects.filter(
        user=request.user
    ).select_related('product')
    return render(request, 'store/wishlist.html', {'items': items})
