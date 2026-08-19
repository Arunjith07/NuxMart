"""
accounts/forms.py
Registration and profile forms for all user types
"""
import re

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser, UserAddress

VALID_PINCODE_PREFIXES = (
    #'11',  # Delhi
    #'12', '13',  # Haryana
    #'14', '15', '16',  # Punjab
    #'17',  # Himachal Pradesh
    #'18', '19',  # Jammu & Kashmir
    #'20', '21', '22', '23', '24', '25', '26', '27', '28',  # UP
    #'30', '31', '32', '33', '34',  # Rajasthan
    #'36', '37', '38', '39',  # Gujarat
    #'40', '41', '42', '43', '44', '45',  # Maharashtra
    #'46', '47', '48',  # Madhya Pradesh (some)
    #'49',  # Chhattisgarh (some)
    #'50', '51', '52', '53',  # Andhra Pradesh / Telangana
    #'56', '57', '58', '59',  # Karnataka
    '60', '61', '62', '63', '611001',  # Tamil Nadu
    #'67', '68', '69',  # Kerala
    #'70', '71', '72', '73', '74',  # West Bengal
    #'75', '76', '77',  # Odisha
    #'78',  # Assam
    #'79',  # Northeast
    #'80', '81', '82', '83', '84', '85',  # Bihar / Jharkhand
    #'90', '91', '92', '93', '94',  # Military / APO
)


def validate_indian_pincode(pincode):
    """
    Validates Indian pincode:
    1. Must be exactly 6 digits
    2. Must not start with 0
    3. First 2 digits must be a valid zone
    """
    pincode = pincode.strip()

    # Rule 1: exactly 6 digits, numbers only
    if not re.match(r'^\d{6}$', pincode):
        raise forms.ValidationError(
            'Pincode must be exactly 6 digits (numbers only).'
        )

    # Rule 2: cannot start with 0
    if pincode.startswith('0'):
        raise forms.ValidationError(
            'Invalid pincode. Indian pincodes do not start with 0.'
        )

    # Rule 3: first 2 digits must be valid zone
    prefix = pincode[:2]
    if prefix not in VALID_PINCODE_PREFIXES:
        raise forms.ValidationError(
            f'"{pincode}" is not a valid Indian pincode. '
            'Please enter your correct area pincode.'
        )

    return pincode


class CustomerRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    phone = forms.CharField(max_length=15, required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email',
                  'phone', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['email'].widget.attrs['placeholder'] = 'your@email.com'
        self.fields['phone'].widget.attrs['placeholder'] = '+91 9999999999'


class SellerRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    phone = forms.CharField(max_length=15, required=True)

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email',
                  'phone', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class CustomLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Username or Email'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'phone',
                  'address', 'city', 'state', 'pincode', 'profile_picture']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={
                'class': 'form-control',
                'maxlength': '6',
                'inputmode': 'numeric',
                'placeholder': '6-digit pincode',
            }),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_pincode(self):
            pincode = self.cleaned_data.get('pincode', '').strip()
            if pincode:  # pincode is optional in profile
                return validate_indian_pincode(pincode)
            return pincode


class AddressForm(forms.ModelForm):
    class Meta:
        model = UserAddress
        fields = ['label', 'full_name', 'phone', 'address_line1',
                  'address_line2', 'city', 'state', 'pincode', 'is_default']
        widgets = {f: forms.TextInput(attrs={'class': 'form-control'})
                   for f in ['label', 'full_name', 'phone', 'address_line1',
                              'address_line2', 'city', 'state', 'pincode']}
'''class DeliveryRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=15, required=True)
    address = forms.CharField(widget=forms.Textarea, required=False)  # optional

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'phone', 'address', 'password1', 'password2']'''
class DeliveryRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    phone = forms.CharField(max_length=15, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    address = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}), required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'phone', 'address', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data['phone']
        user.address = self.cleaned_data['address']
        user.user_type = 'delivery'
        user.is_approved = True   # or False if you want admin approval
        if commit:
            user.save()
        return user