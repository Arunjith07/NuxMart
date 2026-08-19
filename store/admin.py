"""
store/admin.py
"""

from django.contrib import admin
from .models import Category, Product, ProductImage, ProductReview, Cart, CartItem, Wishlist


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'order']
    list_editable = ['is_active', 'order']
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ['is_active', 'parent']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'seller', 'category', 'price', 'mrp',
                    'stock', 'is_active', 'is_approved', 'is_featured', 'created_at']
    list_filter = ['is_approved', 'is_active', 'is_featured', 'category']
    list_editable = ['is_approved', 'is_active', 'is_featured', 'stock', 'price']
    search_fields = ['name', 'seller__username', 'sku', 'brand']
    #prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline]
    readonly_fields = ['views_count', 'created_at', 'updated_at']
    actions = ['approve_products', 'reject_products', 'mark_featured']

    def approve_products(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f'{count} product(s) approved.')
    approve_products.short_description = 'Approve selected products'

    def reject_products(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f'{count} product(s) rejected.')
    reject_products.short_description = 'Reject selected products'

    def mark_featured(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f'{count} product(s) marked as featured.')
    mark_featured.short_description = 'Mark as featured'


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'title', 'is_approved', 'created_at']
    list_editable = ['is_approved']
    list_filter = ['rating', 'is_approved']
    search_fields = ['product__name', 'user__username']
