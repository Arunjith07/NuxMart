"""
seller/views.py
Phase 5 - Complete B2B Seller Portal views
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta

import seller
from accounts.decorators import seller_required
from store.models import Product, ProductImage
from orders.models import Order, OrderItem
from .models import SellerProfile, SellerPayout
from .forms import SellerProfileForm, ProductUploadForm, ProductImageForm
from orders.models import ReturnRequest, OrderItem

@seller_required
def seller_dashboard(request):
    profile, created = SellerProfile.objects.get_or_create(
        user=request.user,
        defaults={'shop_name': f"{request.user.username}'s Shop", 'business_address': ''}
    )

    # Stats
    my_products = Product.objects.filter(seller=request.user)
    sold_items = OrderItem.objects.filter(
        seller=request.user,
        order__payment_status=True
    )

    today = timezone.now().date()
    last_30 = today - timedelta(days=30)

    total_revenue = sold_items.aggregate(
        total=Sum('price')
    )['total'] or 0

    monthly_revenue = sold_items.filter(
        order__created_at__date__gte=last_30
    ).aggregate(total=Sum('price'))['total'] or 0

    recent_orders = OrderItem.objects.filter(
        seller=request.user
    ).select_related('order', 'order__user').order_by(
        '-order__created_at'
    )[:10]
    seller = request.user
    total_orders = Order.objects.filter(
        items__seller=seller
    ).exclude(status='cancelled').distinct().count()
    pending_orders = OrderItem.objects.filter(
        seller=request.user,
        order__status__in=['pending', 'confirmed']
    ).count()

    stats = {
        'total_products': my_products.count(),
        'approved': my_products.filter(is_approved=True).count(),
        'pending_approval': my_products.filter(is_approved=False).count(),
        'out_of_stock': my_products.filter(stock=0).count(),
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'total_orders': sold_items.count(),
        'pending_orders': pending_orders,
        'total_orders': total_orders,
    }

    return render(request, 'seller/dashboard.html', {
        'profile': profile,
        'stats': stats,
        'recent_orders': recent_orders,
    })


@seller_required
def seller_profile_view(request):
    profile, _ = SellerProfile.objects.get_or_create(
        user=request.user,
        defaults={'shop_name': f"{request.user.username}'s Shop", 'business_address': ''}
    )
    if request.method == 'POST':
        form = SellerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Shop profile updated successfully!')
            return redirect('seller:profile')
    else:
        form = SellerProfileForm(instance=profile)
    return render(request, 'seller/profile.html', {'form': form, 'profile': profile})


@seller_required
def seller_products(request):
    products = Product.objects.filter(
        seller=request.user
    ).select_related('category').order_by('-created_at')

    # Filter
    status = request.GET.get('status')
    if status == 'approved':
        products = products.filter(is_approved=True)
    elif status == 'pending':
        products = products.filter(is_approved=False)
    elif status == 'out_of_stock':
        products = products.filter(stock=0)

    return render(request, 'seller/products.html', {
        'products': products,
        'status': status
    })


@seller_required
def upload_product(request):
    if request.method == 'POST':
        form = ProductUploadForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user
            product.is_approved = False  # Admin must approve
            product.is_active = True
            product.save()

            # Handle multiple extra images
            images = request.FILES.getlist('extra_images')
            for img in images[:5]:  # max 5 extra images
                ProductImage.objects.create(product=product, image=img)

            messages.success(
                request,
                'Product submitted for admin approval! It will be live once approved.'
            )
            return redirect('seller:products')
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = ProductUploadForm()
    return render(request, 'seller/upload_product.html', {'form': form})


@seller_required
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if request.method == 'POST':
        form = ProductUploadForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save(commit=False)
            product.is_approved = False  # Needs re-approval after edit
            product.save()

            # Handle new extra images
            images = request.FILES.getlist('extra_images')
            for img in images[:5]:
                ProductImage.objects.create(product=product, image=img)

            messages.success(request, 'Product updated. Awaiting re-approval.')
            return redirect('seller:products')
    else:
        form = ProductUploadForm(instance=product)

    gallery = product.images.all()
    return render(request, 'seller/edit_product.html', {
        'form': form,
        'product': product,
        'gallery': gallery
    })


@seller_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'"{product_name}" deleted successfully.')
        return redirect('seller:products')
    return render(request, 'seller/confirm_delete.html', {'product': product})


@seller_required
def delete_product_image(request, image_id):
    image = get_object_or_404(ProductImage, id=image_id, product__seller=request.user)
    product_pk = image.product.pk
    image.delete()
    messages.success(request, 'Image deleted.')
    return redirect('seller:edit_product', pk=product_pk)



'''def seller_orders(request):
    order_items = OrderItem.objects.filter(
        seller=request.user
    ).select_related('order', 'order__user', 'product').order_by('-order__created_at')

    status_filter = request.GET.get('status')
    if status_filter:
        order_items = order_items.filter(order__status=status_filter)

    return render(request, 'seller/orders.html', {
        'order_items': order_items,
        'status_filter': status_filter,
    })'''

@seller_required
def seller_orders(request):
    # Only sellers
    if request.user.user_type != 'seller':
        messages.error(request, 'Access denied.')
        return redirect('store:home')

    # Get all order items where seller is the logged-in user
    order_items = OrderItem.objects.filter(
        seller=request.user
    ).select_related('order', 'product', 'order__user').order_by('-order__created_at')

    # Optional: filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        order_items = order_items.filter(order__status=status_filter)

    # Annotate each item with extra fields for template
    for item in order_items:
        item.subtotal = item.price * item.quantity
        item.product_name = item.product.name
        item.product_sku = item.product.sku if hasattr(item.product, 'sku') else ''

    context = {
        'order_items': order_items,
        'status_filter': status_filter,
        'order': Order,  # to access STATUS_CHOICES in template
    }
    return render(request, 'seller/orders.html', context)


@seller_required
def seller_earnings(request):
    profile = get_object_or_404(SellerProfile, user=request.user)

    paid_items = OrderItem.objects.filter(
        seller=request.user,
        order__payment_status=True
    )
    total_sales = paid_items.aggregate(
        total=Sum('price')
    )['total'] or 0

    commission = total_sales * profile.commission_rate / 100
    net_earnings = total_sales - commission

    payouts = SellerPayout.objects.filter(seller=profile).order_by('-requested_at')

    return render(request, 'seller/earnings.html', {
        'profile': profile,
        'total_sales': total_sales,
        'commission': commission,
        'net_earnings': net_earnings,
        'payouts': payouts,
    })


# apps/sellers/views.py
@seller_required
def update_order_status(request, order_id):
    if request.user.user_type != 'seller':
        messages.error(request, 'Access denied.')
        return redirect('store:home')

    order = get_object_or_404(Order, id=order_id)
    # Ensure this seller actually has items in this order
    if not OrderItem.objects.filter(order=order, seller=request.user).exists():
        messages.error(request, 'You are not authorized to update this order.')
        return redirect('seller:orders')

    new_status = request.POST.get('status')
    if new_status in dict(Order.STATUS_CHOICES):
        # Optional: restrict which statuses can be set
        allowed = ['confirmed', 'shipped', 'delivered']
        if new_status in allowed:
            order.status = new_status
            order.save()
            messages.success(request, f'Order status updated to {order.get_status_display()}')
        else:
            messages.error(request, 'Invalid status update.')
    else:
        messages.error(request, 'Invalid status.')

    return redirect('seller:orders')

#new add
# apps/sellers/views.py (add these new functions)

'''@seller_required
def order_detail(request, order_id):
    """
    View full order details for a seller.
    Shows customer info, all items, shipping address, payment details.
    """
    order = get_object_or_404(Order, id=order_id)

    # Verify this seller has items in this order
    seller_items = OrderItem.objects.filter(order=order, seller=request.user)
    if not seller_items.exists():
        messages.error(request, 'You are not authorized to view this order.')
        return redirect('seller:orders')

    # Get all items (including those from other sellers) for display
    all_items = order.items.select_related('product', 'seller').all()

    # Calculate seller's share
    seller_total = seller_items.aggregate(
        total=Sum('price')
    )['total'] or 0

    context = {
        'order': order,
        'all_items': all_items,
        'seller_items': seller_items,
        'seller_total': seller_total,
        'is_accept_allowed': order.order_status == 'pending',
    }
    return render(request, 'seller/order_detail.html', context)'''


@seller_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    # Verify this seller has items in this order
    seller_items = OrderItem.objects.filter(order=order, seller=request.user)
    if not seller_items.exists():
        messages.error(request, 'You are not authorized to view this order.')
        return redirect('seller:orders')

    # Get ALL items of this order (including other sellers)
    all_items = order.items.select_related('product', 'seller').all()

    # Calculate seller's share
    seller_total = seller_items.aggregate(
        total=Sum('price')
    )['total'] or 0

    context = {
        'order': order,
        #'all_items': all_items,
        #'seller_items': seller_items,
        'order_items': seller_items,
        'seller_total': seller_total,
        'is_accept_allowed': order.status == 'pending',
    }
    return render(request, 'seller/order_detail.html', context)


@seller_required
def accept_order(request, order_id):
    """
    Seller accepts the order -> status changes from 'pending' to 'confirmed'.
    """
    order = get_object_or_404(Order, id=order_id)

    # Verify this seller has items in this order
    if not OrderItem.objects.filter(order=order, seller=request.user).exists():
        messages.error(request, 'You are not authorized to accept this order.')
        return redirect('seller:orders')

    # Only pending orders can be accepted
    if order.status != 'pending':
        messages.warning(request, 'This order has already been processed.')
        return redirect('seller:order_detail', order_id=order.id)

    # Update status
    order.status = 'confirmed'
    order.save()

    messages.success(
        request,
        f'✅ Order #{order.order_number} accepted! Customer has been notified.'
    )
    return redirect('seller:order_detail', order_id=order.id)


@seller_required
def reject_order(request, order_id):
    """
    Seller rejects the order -> status changes to 'cancelled'.
    """
    order = get_object_or_404(Order, id=order_id)

    if not OrderItem.objects.filter(order=order, seller=request.user).exists():
        messages.error(request, 'You are not authorized.')
        return redirect('seller:orders')

    if order.status != 'pending':
        messages.warning(request, 'This order cannot be cancelled.')
        return redirect('seller:order_detail', order_id=order.id)

    order.status = 'cancelled'
    order.save()

    messages.warning(
        request,
        f'❌ Order #{order.order_number} rejected. Customer has been notified.'
    )
    return redirect('seller:orders')


@seller_required
def return_requests(request):
    # get all return requests for items sold by this seller
    returns = ReturnRequest.objects.filter(
        order_item__seller=request.user
    ).select_related('order_item', 'order_item__product', 'user').order_by('-requested_at')

    return render(request, 'seller/returns.html', {'returns': returns})


@seller_required
def handle_return(request, return_id):
    return_req = get_object_or_404(ReturnRequest, id=return_id, order_item__seller=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            return_req.status = 'approved'
            return_req.save()
            # Optionally, later you can mark as refunded
            messages.success(request, f'Return #{return_req.id} approved.')
        elif action == 'reject':
            return_req.status = 'rejected'
            return_req.save()
            messages.warning(request, f'Return #{return_req.id} rejected.')
        elif action == 'refund':
            # mark as refunded – you can also trigger payment refund later
            return_req.status = 'refunded'
            return_req.save()
            messages.success(request, f'Return #{return_req.id} refunded.')
        return redirect('seller:return_requests')

    return render(request, 'seller/handle_return.html', {'return_req': return_req})