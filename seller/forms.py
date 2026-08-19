"""
seller/forms.py
Forms for seller profile and product management
"""

from django import forms
from .models import SellerProfile
from store.models import Product, ProductImage


class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = SellerProfile
        fields = [
            'shop_name', 'shop_logo', 'shop_banner', 'shop_description',
            'gst_number', 'pan_number', 'business_address',
            'business_city', 'business_state', 'business_pincode',
            'bank_name', 'bank_account', 'ifsc_code', 'account_holder_name'
        ]
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': 'form-control'}),
            'shop_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'gst_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '22AAAAA0000A1Z5'}),
            'pan_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'AAAAA9999A'}),
            'business_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'business_city': forms.TextInput(attrs={'class': 'form-control'}),
            'business_state': forms.TextInput(attrs={'class': 'form-control'}),
            'business_pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_account': forms.TextInput(attrs={'class': 'form-control'}),
            'ifsc_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'SBIN0001234'}),
            'account_holder_name': forms.TextInput(attrs={'class': 'form-control'}),
            'shop_logo': forms.FileInput(attrs={'class': 'form-control'}),
            'shop_banner': forms.FileInput(attrs={'class': 'form-control'}),
        }


class ProductUploadForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'category', 'name', 'description', 'short_description',
            'price', 'mrp', 'stock', 'image', 'brand', 'weight'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Product name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'short_description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Brief description (max 500 chars)'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Selling price (₹)'}),
            'mrp': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Maximum retail price (₹)'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Available quantity'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Weight in kg'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        price = cleaned_data.get('price')
        mrp = cleaned_data.get('mrp')
        if price and mrp and price > mrp:
            raise forms.ValidationError('Selling price cannot be higher than MRP.')
        return cleaned_data


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ['image', 'alt_text']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'alt_text': forms.TextInput(attrs={'class': 'form-control'}),
        }
