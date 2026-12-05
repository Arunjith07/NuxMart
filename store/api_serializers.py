from rest_framework import serializers
from .models import Product, Category, SellerProduct, ProductReview

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'image', 'parent']

class SellerProductSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='get_shop_name', read_only=True)
    class Meta:
        model = SellerProduct
        fields = ['id', 'price', 'stock', 'is_active', 'shop_name']

class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    seller_listings = SellerProductSerializer(many=True, read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description', 'short_description',
            'price', 'mrp', 'image', 'brand', 'weight',
            'is_featured', 'discount_percent', 'category', 'seller_listings'
        ]

class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)
    class Meta:
        model = ProductReview
        fields = ['id', 'user', 'rating', 'title', 'comment', 'created_at']