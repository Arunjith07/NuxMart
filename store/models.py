"""
store/models.py
Phase 2 - Products, Categories, Cart, Wishlist
"""
import uuid

from django.db import models
from django.conf import settings
from django.utils.text import slugify

def make_unique_slug(model_class, name, instance_id=None):
    """
    Generate a unique slug for any model.
    If 'apple-juice' exists, tries 'apple-juice-2', 'apple-juice-3' etc.
    instance_id = pk of the current record (to allow saving same record again).
    """
    base_slug = slugify(name)
    if not base_slug:
        base_slug = 'product'

    slug      = base_slug
    counter   = 2

    qs = model_class.objects.filter(slug=slug)
    if instance_id:
        qs = qs.exclude(pk=instance_id)

    while qs.exists():
        slug = f'{base_slug}-{counter}'
        counter += 1
        qs = model_class.objects.filter(slug=slug)
        if instance_id:
            qs = qs.exclude(pk=instance_id)

    return slug
class Category(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='children'
    )
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='products',
        null=True, blank=True
        # null = platform/admin product; set = seller-uploaded product
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name='products'
    )
    #sub_category = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=300)
    slug = models.SlugField( max_length=300)
    description = models.TextField()
    short_description = models.CharField(max_length=500, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/')
    sku = models.CharField(max_length=50, unique=True, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    '''def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.sku:
            import uuid
            self.sku = str(uuid.uuid4())[:8].upper()
        super().save(*args, **kwargs)'''

    def save(self, *args, **kwargs):
        # ── Auto-generate unique slug ─────────────────────────
        # Called on both CREATE and UPDATE.
        # On UPDATE: if name hasn't changed the existing slug is kept.
        if not self.slug:
            # New product — build unique slug from name
            self.slug = make_unique_slug(Product, self.name, self.pk)
        else:
            # Existing product — regenerate only if name changed
            expected_base = slugify(self.name)
            current_base = self.slug.rsplit('-', 1)[0] if '-' in self.slug else self.slug

            # Check if current slug starts with the name's base slug
            if not self.slug.startswith(expected_base):
                self.slug = make_unique_slug(Product, self.name, self.pk)

        # ── Auto-generate SKU ─────────────────────────────────
        if not self.sku:
            self.sku = uuid.uuid4().hex[:8].upper()

        super().save(*args, **kwargs)
    def discount_percent(self):
        if self.mrp and self.mrp > self.price:
            return int(((self.mrp - self.price) / self.mrp) * 100)
        return 0

    def is_in_stock(self):
        listings = self.seller_listings.filter(is_active=True)
        if listings.exists():
            # Has seller listings — check if any have stock
            return listings.filter(stock__gt=0).exists()
        else:
            # No seller listings — use product's own stock field
            return self.stock > 0

    def get_available_sellers(self):
        """All active seller listings sorted cheapest first."""
        return self.seller_listings.filter(
            is_active=True, stock__gt=0
        ).select_related(
            'seller', 'seller__seller_profile'
        ).order_by('price')

    def get_cheapest_seller(self):
        cheapest = self.get_available_sellers()
        return cheapest.first() if cheapest.exists() else None

    def __str__(self):
        return self.name


class SellerProduct(models.Model):
    """
    One row per seller who lists this product.
    Each seller sets their own price and stock.
    """
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        related_name='seller_listings'
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seller_listings'
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'seller')
        ordering = ['price']

    def get_shop_name(self):
        try:
            return self.seller.seller_profile.shop_name
        except Exception:
            return self.seller.username

    def __str__(self):
        return f'{self.get_shop_name()} — {self.product.name} ₹{self.price}'

class ProductImage(models.Model):
    """Multiple images per product"""
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='images'
    )
    image = models.ImageField(upload_to='products/gallery/')
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']


class ProductReview(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='reviews'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200)
    comment = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'user')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.product.name} ({self.rating}★)"


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_total(self):
        return sum(item.subtotal() for item in self.items.all())

    def get_item_count(self):
        return sum(item.quantity for item in self.items.all())

    def __str__(self):
        return f"Cart - {self.user.username}"


'''class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name='items'
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE
    )
    seller_listing = models.ForeignKey(
        SellerProduct,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='cart_items'
    )
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('cart', 'product')

    def subtotal(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"'''
class CartItem(models.Model):
    cart           = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name='items'
    )
    product        = models.ForeignKey(Product, on_delete=models.CASCADE)
    seller_listing = models.ForeignKey(
        SellerProduct,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='cart_items'
    )
    quantity       = models.PositiveIntegerField(default=1)
    added_at       = models.DateTimeField(auto_now_add=True)

    def subtotal(self):
        if self.seller_listing and self.seller_listing.price:
            price = self.seller_listing.price
        else:
            price = self.product.price
        return price * self.quantity

    def unit_price(self):
        if self.seller_listing and self.seller_listing.price:
            return self.seller_listing.price
        return self.product.price

    def get_seller_name(self):
        if self.seller_listing:
            return self.seller_listing.get_shop_name()
        return 'ShopHub'


class Wishlist(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wishlist'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
