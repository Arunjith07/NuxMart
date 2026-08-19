"""
store/management/commands/seed_products.py

Usage:  python manage.py seed_products

Creates sample products for every subcategory so the store looks full
immediately. Each product gets a placeholder image URL, real price,
and realistic name.
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from store.models import Category, Product
import random

# Map subcategory slug-fragment → list of sample product names + price range
SAMPLE_PRODUCTS = {
    "fruits":               [("Fresh Red Apples (1 kg)", 120, 150), ("Bananas Bunch (6 pcs)", 40, 60), ("Mangoes Alphonso 1 kg", 280, 350), ("Oranges 4 pcs", 80, 100)],
    "vegetables":           [("Tomatoes 500g", 30, 50), ("Onions 1 kg", 40, 60), ("Spinach Bunch", 20, 35), ("Carrots 500g", 45, 60), ("Potatoes 1 kg", 35, 55)],
    "herbs":                [("Fresh Coriander Bunch", 15, 25), ("Curry Leaves 100g", 20, 30), ("Mint Leaves Bunch", 15, 25)],
    "organic":              [("Organic Turmeric Powder 200g", 120, 160), ("Organic Jaggery 500g", 90, 120), ("Organic Ghee 500ml", 480, 550)],
    "bread":                [("Britannia White Bread 400g", 45, 55), ("Brown Bread 350g", 50, 65), ("Multigrain Bread 400g", 55, 70)],
    "buns":                 [("Burger Buns 6 pcs", 40, 55), ("Dinner Rolls 6 pcs", 45, 60), ("Hotdog Buns 4 pcs", 35, 50)],
    "cakes":                [("Chocolate Truffle Cake 500g", 350, 450), ("Black Forest Cake Slice", 80, 120), ("Eggless Vanilla Cake 250g", 180, 220)],
    "cookies":              [("Parle-G Biscuits 800g", 60, 75), ("Bourbon Biscuits 200g", 40, 50), ("Oreo Cookies 120g", 55, 70), ("Choco Chip Cookies 150g", 90, 120)],
    "milk":                 [("Amul Toned Milk 1L", 58, 65), ("Full Cream Milk 500ml", 32, 38), ("Nandini Gold Milk 1L", 60, 68)],
    "butter":               [("Amul Butter 100g", 55, 65), ("Amul Butter 500g", 260, 290), ("Britannia Butter 100g", 52, 62)],
    "cheese":               [("Amul Processed Cheese 200g", 110, 130), ("Mozzarella Block 200g", 160, 200), ("Cheddar Slices 200g", 145, 170)],
    "curd":                 [("Amul Curd 400g", 40, 50), ("Nestle Curd 200g", 25, 32), ("Homestyle Curd 500g", 55, 65)],
    "eggs":                 [("White Eggs 12 pcs", 90, 110), ("Brown Eggs 6 pcs", 55, 70), ("Farm Fresh Eggs 30 pcs", 210, 250)],
    "rice":                 [("Basmati Rice 1 kg", 120, 160), ("Sona Masoori Rice 5 kg", 300, 380), ("Brown Rice 1 kg", 130, 170)],
    "flour":                [("Aashirvaad Atta 5 kg", 230, 270), ("Maida 1 kg", 40, 55), ("Besan (Gram Flour) 500g", 55, 75)],
    "lentils":              [("Toor Dal 500g", 85, 110), ("Moong Dal 500g", 90, 115), ("Masoor Dal 500g", 75, 95), ("Chana Dal 500g", 70, 90)],
    "cooking":              [("Sundrop Sunflower Oil 1L", 135, 155), ("Fortune Mustard Oil 1L", 140, 165), ("Coconut Oil 500ml", 120, 150)],
    "sugar":                [("Sugar 1 kg", 45, 55), ("Rock Salt 500g", 30, 45), ("Sendha Namak 1 kg", 55, 75), ("Powdered Sugar 500g", 42, 55)],
    "spices":               [("Red Chilli Powder 200g", 65, 85), ("Garam Masala 100g", 55, 75), ("Cumin Seeds 100g", 45, 60), ("Coriander Powder 200g", 50, 70)],
    "chips":                [("Lays Classic Salted 52g", 20, 25), ("Bingo Mad Angles 60g", 20, 25), ("Pringles Original 110g", 110, 130), ("Kurkure Masala 90g", 25, 30)],
    "chocolates":           [("Dairy Milk Silk 60g", 85, 95), ("Kit Kat 4 Finger 41g", 40, 50), ("5 Star 40g", 20, 25), ("Ferrero Rocher 3 pcs", 130, 150)],
    "candy":                [("Mentos Mint Roll", 10, 15), ("Alpenliebe Lollipop 6 pcs", 30, 40), ("Pulse Candy (Pack of 20)", 20, 30)],
    "tea":                  [("Tata Tea Gold 250g", 140, 165), ("Red Label Tea 250g", 120, 145), ("Bru Gold Coffee 50g", 120, 145), ("Nescafe Classic 50g", 180, 210)],
    "soft":                 [("Coca Cola 2L", 90, 110), ("Pepsi 2L", 90, 105), ("Sprite 500ml", 40, 50), ("7UP 500ml", 40, 50)],
    "juices":               [("Real Mango Juice 1L", 85, 105), ("Tropicana Orange 1L", 95, 115), ("Raw Pressery Apple 250ml", 65, 80)],
    "water":                [("Bisleri Water 1L", 20, 25), ("Kinley Water 500ml", 15, 20), ("Aquafina 1L", 20, 25)],
    "detergents":           [("Ariel Matic 1 kg", 210, 250), ("Surf Excel 500g", 110, 135), ("Tide Plus 1 kg", 180, 220)],
    "dishwashing":          [("Vim Dishwash Bar 200g", 30, 40), ("Pril Lime Liquid 500ml", 80, 100), ("Exo Dish Wash 500ml", 75, 95)],
    "floor":                [("Lizol Floor Cleaner 500ml", 120, 145), ("Harpic Power Plus 500ml", 100, 125), ("Colin Glass Cleaner 500ml", 90, 115)],
    "garbage":              [("Compostable Garbage Bags 30pcs", 80, 110), ("Black Garbage Bags 50pcs", 60, 85), ("Biodegradable Bags 25pcs", 70, 90)],
    "soaps":                [("Dove Body Wash 250ml", 160, 190), ("Dettol Original Soap 75g×4", 90, 115), ("Lux Soft Touch Soap 100g", 35, 45)],
    "shampoo":              [("Head & Shoulders 340ml", 280, 320), ("Pantene Pro-V 340ml", 260, 300), ("Dove Intense Repair 340ml", 290, 330)],
    "toothpaste":           [("Colgate Strong Teeth 200g", 110, 130), ("Pepsodent Gum Care 150g", 95, 115), ("Oral-B Complete 150g", 120, 145)],
    "skincare":             [("Nivea Soft Cream 100ml", 130, 160), ("Vaseline Intensive Care 100ml", 90, 115), ("Pond's Cold Cream 100ml", 85, 110)],
    "baby":                 [("Cerelac Rice 300g", 220, 260), ("Nestum Multi Grain 250g", 200, 240), ("Farex Stage 1 300g", 190, 230)],
    "diapers":              [("Pampers New Born 20pcs", 320, 380), ("Huggies Wonder Pants M 18pcs", 340, 400), ("MamyPoko Pants L 28pcs", 430, 500)],
    "wipes":                [("Pampers Baby Wipes 72 pcs", 180, 220), ("Huggies Thick Baby Wipes 80pcs", 190, 230), ("Mee Mee Baby Wipes 72pcs", 160, 200)],
    "dry":                  [("Almonds 250g", 280, 330), ("Cashews 250g", 320, 380), ("Walnuts 250g", 360, 420), ("Raisins 200g", 130, 160)],
    "protein":              [("MuscleBlaze Whey Protein 1 kg", 1800, 2200), ("Optimum Nutrition Gold Standard 1 kg", 3500, 4000), ("MyProtein Impact Whey 500g", 900, 1100)],
}


def match_products(subcategory_name):
    """Find matching sample products by partial keyword in subcategory name."""
    name_lower = subcategory_name.lower()
    for key, items in SAMPLE_PRODUCTS.items():
        if key in name_lower or name_lower.startswith(key[:4]):
            return items
    return []


class Command(BaseCommand):
    help = 'Seed sample products for every subcategory'

    def handle(self, *args, **options):
        subcategories = Category.objects.filter(
            parent__isnull=False, is_active=True
        ).select_related('parent')

        created_count = 0

        for sub in subcategories:
            samples = match_products(sub.name)
            if not samples:
                self.stdout.write(self.style.WARNING(f'  No samples mapped for: {sub.name}'))
                continue

            for product_name, min_p, max_p in samples:
                slug = slugify(product_name)
                # ensure unique slug
                base_slug = slug
                counter = 1
                while Product.objects.filter(slug=slug).exists():
                    slug = f"{base_slug}-{counter}"
                    counter += 1

                price = random.randint(min_p, max_p)
                mrp   = int(price * random.uniform(1.1, 1.35))

                Product.objects.create(
                    category=sub,
                    seller=None,           # platform product (admin)
                    name=product_name,
                    slug=slug,
                    description=f"High-quality {product_name}. Fresh and genuine product sourced from trusted suppliers. Best value for money.",
                    short_description=f"Premium {sub.name.lower()} — {product_name}",
                    price=price,
                    mrp=mrp,
                    stock=random.randint(10, 100),
                    brand=random.choice(["ShopHub Brand", "Generic", "Local Farm", "Premium Select", ""]),
                    is_active=True,
                    is_approved=True,
                    is_featured=random.random() < 0.2,  # 20% featured
                )
                created_count += 1
                self.stdout.write(f'  ✓ {product_name}  ({sub.parent.name} → {sub.name})')

        self.stdout.write(
            self.style.SUCCESS(f'\n✅ Created {created_count} sample products across all subcategories!')
        )
        self.stdout.write(
            self.style.WARNING('Note: Products have no images. Upload images via /admin/store/product/')
        )