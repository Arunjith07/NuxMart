# ShopHub — Django E-Commerce Platform
### Complete Step-by-Step Setup Guide (All 8 Phases)

---

## PROJECT STRUCTURE

```
ecommerce_project/
├── ecommerce/          ← Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/           ← Users, login, registration
├── store/              ← Products, cart, wishlist
├── orders/             ← Checkout, order tracking
├── seller/             ← B2B seller portal
├── payments/           ← Razorpay, Stripe, COD
├── templates/          ← All HTML templates
├── static/             ← CSS, JS, images
├── media/              ← User-uploaded files
├── manage.py
├── requirements.txt
├── .env.example
├── nginx.conf
└── shophub.service
```

---

## ═══════════════════════════════════
## PHASE 1 — Environment Setup
## ═══════════════════════════════════

### Step 1: Install prerequisites

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv mysql-server libmysqlclient-dev -y

# Start MySQL
sudo systemctl start mysql
sudo systemctl enable mysql
```

### Step 2: Create virtual environment

```bash
cd ~
python3 -m venv ecommerce_env

# Activate (Linux/Mac)
source ecommerce_env/bin/activate

# Activate (Windows)
ecommerce_env\Scripts\activate
```

### Step 3: Install all Python packages

```bash
pip install -r requirements.txt
```

### Step 4: Create MySQL database

```sql
-- Log in: mysql -u root -p
CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'ecom_user'@'localhost' IDENTIFIED BY 'StrongPass123!';
GRANT ALL PRIVILEGES ON ecommerce_db.* TO 'ecom_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### Step 5: Configure environment

```bash
cp .env.example .env
nano .env   # Fill in your values
```

---

## ═══════════════════════════════════
## PHASE 2 — Project Structure & Models
## ═══════════════════════════════════

### Step 1: Copy the project files

Place all files from this package into your project folder.

### Step 2: Run migrations

```bash
python manage.py makemigrations accounts
python manage.py makemigrations store
python manage.py makemigrations orders
python manage.py makemigrations seller
python manage.py makemigrations payments
python manage.py migrate
```

### Step 3: Create admin superuser

```bash
python manage.py createsuperuser
# Enter username, email, password when prompted
```

### Step 4: Create static files directory

```bash
mkdir -p static/css static/js static/images
mkdir -p media/products media/categories media/profiles media/shops
```

### Step 5: Test the server

```bash
python manage.py runserver
# Open: http://127.0.0.1:8000
```

---

## ═══════════════════════════════════
## PHASE 3 — Authentication System
## ═══════════════════════════════════

### Files involved:
- `accounts/models.py`    ← CustomUser model
- `accounts/forms.py`     ← Registration forms
- `accounts/views.py`     ← Login/register/profile views
- `accounts/decorators.py`← seller_required, customer_required
- `accounts/urls.py`      ← URL routing
- `accounts/admin.py`     ← Admin panel setup

### User Types:
| Type     | is_approved | Access |
|----------|-------------|--------|
| customer | True (auto) | Shop, cart, orders |
| seller   | False (manual) | Seller portal after admin approves |
| admin    | True | Full admin panel |

### Test Authentication:
1. Go to `/accounts/register/` — Register as customer
2. Go to `/accounts/register/seller/` — Register as B2B seller
3. Go to `/admin/` — Login with superuser
4. In admin → CustomUser → approve the seller account
5. Seller can now login and access `/seller/`

---

## ═══════════════════════════════════
## PHASE 4 — Products & Shopping Cart
## ═══════════════════════════════════

### Files involved:
- `store/models.py`              ← Product, Category, Cart, Wishlist
- `store/views.py`               ← Home, list, detail, cart views
- `store/context_processors.py`  ← Cart count in all templates
- `store/admin.py`               ← Product approval in admin
- `templates/store/`             ← All store templates

### Add sample data via Admin:
1. Go to `/admin/store/category/add/` — Add categories
2. Go to `/admin/store/product/add/` — Add featured products
3. Set `is_approved=True` and `is_active=True`
4. Visit homepage to see products

### Key URLs:
```
/                           → Home page
/products/                  → All products
/products/?category=slug    → Filter by category
/products/?q=keyword        → Search
/products/product-slug/     → Product detail
/cart/                      → Shopping cart
/wishlist/                  → Wishlist
```

---

## ═══════════════════════════════════
## PHASE 5 — B2B Seller Portal
## ═══════════════════════════════════

### Files involved:
- `seller/models.py`  ← SellerProfile, SellerPayout
- `seller/forms.py`   ← ProductUploadForm, SellerProfileForm
- `seller/views.py`   ← Dashboard, products, orders, earnings
- `seller/urls.py`    ← Seller URL routes
- `seller/admin.py`   ← Seller management in admin
- `templates/seller/` ← All seller templates

### Seller Workflow:
```
1. Register → /accounts/register/seller/
2. Wait for admin approval → /admin/ → Users → Approve seller
3. Login → redirected to /seller/ (dashboard)
4. Setup shop → /seller/profile/
5. Upload product → /seller/products/upload/
6. Product goes to admin for review → /admin/store/product/
7. Admin approves → Product goes LIVE on store
8. Orders come in → /seller/orders/
9. Track earnings → /seller/earnings/
```

### Admin: Approve Seller Products
1. Go to `/admin/store/product/`
2. Select pending products
3. Action → "Approve selected products"
4. Products are now live at `/products/`

---

## ═══════════════════════════════════
## PHASE 6 — Payment Integration
## ═══════════════════════════════════

### Files involved:
- `payments/views.py` ← Razorpay, Stripe, COD logic
- `payments/urls.py`  ← Payment URL routes

### RAZORPAY SETUP (India):
```bash
# 1. Sign up at https://razorpay.com
# 2. Go to Settings → API Keys → Generate Test Key
# 3. Add to .env:
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxx
RAZORPAY_KEY_SECRET=your_secret_here
```

### STRIPE SETUP (Global):
```bash
# 1. Sign up at https://stripe.com
# 2. Go to Developers → API Keys
# 3. Add to .env:
STRIPE_PUBLIC_KEY=pk_test_xxxxxxxxxx
STRIPE_SECRET_KEY=sk_test_xxxxxxxxxx
```

### Payment Flow:
```
Customer → Checkout → Choose Payment Method
    ├── Razorpay → Razorpay modal → Pay → /payments/razorpay/callback/ → Order confirmed
    ├── Stripe   → Stripe hosted page → Pay → /payments/stripe/success/ → Order confirmed
    └── COD      → POST /payments/cod/ → Order confirmed (pay on delivery)
```

### Test Razorpay:
- Card: `4111 1111 1111 1111`
- Expiry: Any future date
- CVV: Any 3 digits
- OTP: `1234`

### Test Stripe:
- Card: `4242 4242 4242 4242`
- Expiry: Any future date
- CVV: Any 3 digits

---

## ═══════════════════════════════════
## PHASE 7 — Admin Panel
## ═══════════════════════════════════

### Access: `/admin/` with superuser credentials

### Admin Capabilities:

| Section | What you can do |
|---------|-----------------|
| Users | View all users, approve sellers, deactivate accounts |
| Products | Approve/reject seller products, mark as featured |
| Categories | Create/edit/delete categories with images |
| Orders | View all orders, update status (confirmed/shipped/delivered) |
| Sellers | View seller profiles, verify sellers, set commission rates |
| Reviews | Approve/reject product reviews |
| Payouts | Process seller payout requests |

### Bulk Actions Available:
- Approve / Reject products
- Approve sellers
- Mark products as featured
- Update order status (confirmed / shipped / delivered)

---

## ═══════════════════════════════════
## PHASE 8 — Production Deployment
## ═══════════════════════════════════

### Step 1: Prepare production settings

In `.env`:
```
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
```

### Step 2: Collect static files

```bash
python manage.py collectstatic --noinput
```

### Step 3: Install Gunicorn and Nginx

```bash
pip install gunicorn
sudo apt install nginx -y
```

### Step 4: Test Gunicorn

```bash
gunicorn --workers 3 --bind 0.0.0.0:8000 ecommerce.wsgi:application
```

### Step 5: Setup systemd service

```bash
# Copy service file
sudo cp shophub.service /etc/systemd/system/
# Edit paths inside the file first!
sudo nano /etc/systemd/system/shophub.service

sudo systemctl daemon-reload
sudo systemctl start shophub
sudo systemctl enable shophub
sudo systemctl status shophub
```

### Step 6: Setup Nginx

```bash
sudo cp nginx.conf /etc/nginx/sites-available/shophub
# Edit domain name and paths inside!
sudo nano /etc/nginx/sites-available/shophub

sudo ln -s /etc/nginx/sites-available/shophub /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 7: Setup SSL (HTTPS)

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### Step 8: Create log directory

```bash
sudo mkdir -p /var/log/shophub
sudo chown ubuntu:ubuntu /var/log/shophub
```

---

## KEY URLS REFERENCE

| URL | Description |
|-----|-------------|
| `/` | Home page |
| `/admin/` | Django admin panel |
| `/accounts/login/` | Customer/Seller login |
| `/accounts/register/` | Customer registration |
| `/accounts/register/seller/` | B2B Seller registration |
| `/accounts/profile/` | User profile |
| `/products/` | Product listing |
| `/products/<slug>/` | Product detail |
| `/cart/` | Shopping cart |
| `/orders/checkout/` | Checkout page |
| `/orders/my-orders/` | Order history |
| `/seller/` | Seller dashboard |
| `/seller/products/` | Seller product list |
| `/seller/products/upload/` | Upload new product |
| `/seller/orders/` | Seller orders |
| `/seller/earnings/` | Seller earnings |

---

## FEATURE CHECKLIST

- [x] Customer registration & login
- [x] B2B Seller registration (with admin approval)
- [x] Admin login & full control panel
- [x] Multi-type user system (Customer / Seller / Admin)
- [x] Home page with featured & new arrival products
- [x] Product listing with filters (category, price, sort, search)
- [x] Product detail with gallery, reviews, rating
- [x] Add to cart, update quantity, remove items
- [x] Wishlist (add/remove)
- [x] Razorpay payment (India — cards, UPI, wallets)
- [x] Stripe payment (international cards)
- [x] Cash on Delivery
- [x] Order tracking & history
- [x] Order cancellation (pending/confirmed status)
- [x] Seller dashboard with stats
- [x] Seller product upload (pending admin approval)
- [x] Seller product edit/delete
- [x] Seller order management
- [x] Seller earnings & payout history
- [x] Seller shop profile (GST, bank, logo, banner)
- [x] Admin product approval workflow
- [x] Admin seller approval workflow
- [x] Password reset via email
- [x] Multiple saved addresses per user
- [x] Responsive Bootstrap 5 UI
- [x] Production-ready (Gunicorn + Nginx + SSL)

---

## TROUBLESHOOTING

### MySQL connection error
```bash
# Check MySQL is running
sudo systemctl status mysql
# Test connection
mysql -u ecom_user -p ecommerce_db
```

### Static files not loading
```bash
python manage.py collectstatic
# Ensure STATIC_ROOT is set in settings.py
```

### Images not showing
```bash
# Check MEDIA_ROOT and MEDIA_URL in settings.py
# Check media/ folder has write permissions
chmod 755 media/
```

### Razorpay payment not working
```bash
# Check keys in .env (use rzp_test_ keys for testing)
# Check razorpay_callback URL is not blocked by CSRF
# The callback view uses @csrf_exempt — this is correct
```

### Migrations error
```bash
python manage.py migrate --run-syncdb
# If still failing:
python manage.py migrate --fake-initial
```
