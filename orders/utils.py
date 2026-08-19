# orders/utils.py
import re
from django import forms

VALID_PINCODE_PREFIXES = (
    '60', '61', '62', '63', '611001',  # Tamil Nadu
    # ... add all prefixes you need
)

def validate_indian_pincode(pincode):
    """
    Validates Indian pincode:
    1. Must be exactly 6 digits
    2. Must not start with 0
    3. First 2 digits must be a valid zone
    """
    pincode = pincode.strip()

    if not re.match(r'^\d{6}$', pincode):
        raise forms.ValidationError(
            'Pincode must be exactly 6 digits (numbers only).'
        )

    if pincode.startswith('0'):
        raise forms.ValidationError(
            'Invalid pincode. Indian pincodes do not start with 0.'
        )

    prefix = pincode[:2]
    if prefix not in VALID_PINCODE_PREFIXES:
        raise forms.ValidationError(
            f'"{pincode}" is not a valid Indian pincode. '
            'Please enter your correct area pincode.'
        )

    return pincode