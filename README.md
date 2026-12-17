SQUARE & CO. — Streetwear E-Commerce Platform

A full-stack direct-to-consumer streetwear e-commerce web application built with Python Flask, SQLAlchemy, SQLite, and Tailwind CSS for SQUARE & CO. (240 GSM heavyweight oversized apparel).

Table of Contents

Project Overview

Features

Tech Stack

Complete Folder Structure

Database Schema (models.py)

Routes & Endpoints (app.py & Blueprints)

Environment Variables (.env & config.py)

Step-by-Step Local Setup

Push to GitHub Instructions

.gitignore Template

Project Overview

SQUARE & CO. is a web-based clothing storefront designed for heavyweight oversized streetwear (240 GSM drop-shoulder tees). It handles the full e-commerce lifecycle: browsing products, searching inventory, checking size guides, managing a user-authenticated shopping cart, placing orders (COD / WhatsApp / Razorpay-ready config), tracking order history, generating printable invoices, and managing inventory/orders through an Admin Panel.

Features

Customer Storefront

Home & Latest Drops (/): Displays the 4 most recently added products from the database.

Shop Catalog (/shop): Full product grid with images, pricing, and stock visibility.

Live Search (/search?q=...): Inline expanding search bar in the navbar that filters products by name or description using case-insensitive SQL ILIKE.

Product Detail Page (/product/<id>): Multi-image gallery switcher, fallback default image handling, stock availability badge, size selector (S, M, L, XL), quantity selector, and an interactive Oversized Size Guide Modal (Chest, Length, Shoulder in inches).

User Authentication & Profile

Auth Blueprint (routes/auth.py): User registration, login, and logout powered by Flask-Login.

Customer Profile (/profile): View account details and complete order history sorted by newest first.

Order Cancellation (/cancel_order/<order_id>): Customers can cancel orders currently in Pending Verification status; item quantities are automatically restored to product stock.

Order Invoice (/order/<order_id>/invoice): Clean printable invoice showing line items, subtotal, shipping cost, and total amount (accessible by the order owner or an admin).

Shopping Cart & Checkout

Live Cart Counter: Context processor (inject_cart_count) dynamically displays the total quantity of items in the navbar cart icon.

Cart Management (/cart): Add items with selected size & quantity (POST /add_to_cart/<product_id>), increase/decrease quantities within available stock (/update_cart/<item_id>/<action>), or remove items (/remove_from_cart/<item_id>).

Checkout Flow (/checkout): Automatic shipping calculation (Free shipping on orders ₹1999 and above; otherwise ₹99). Supports COD, WhatsApp (auto-generates a formatted wa.me order summary message), and optional transaction_id logging. Automatically deducts ordered quantities from product stock and clears the cart.

Admin Panel

Admin Blueprint (routes/admin.py): Dedicated dashboard, product CRUD management, and customer order verification/status updates.

Admin Navigation: Conditional navbar links (Admin Panel, Orders, Logout Admin) visible only to authenticated admins.

Tech Stack

Layer

Technology

Backend

Python 3.x, Flask, Flask-Login, Flask-SQLAlchemy

Database

SQLite (instance/square.db, configurable via DATABASE_URI)

Configuration

python-dotenv (.env environment loading)

Frontend

HTML5, Jinja2 Templates, Tailwind CSS (CDN), FontAwesome 6

Payments / Messaging

Razorpay credentials ready in config.py, WhatsApp wa.me checkout integration

Complete Folder Structure

square & co/
├── .env                        # Secret keys, DB URI, Razorpay keys (do not commit)
├── .gitignore                  # Files ignored by Git
├── README.md                   # Complete project documentation
├── app.py                      # Main Flask application & core routes
├── config.py                   # App configuration class (loads .env)
├── models.py                   # SQLAlchemy database models
├── instance/
│   └── square.db               # SQLite database file (auto-created on run)
├── routes/
│   ├── __init__.py             # Routes package initializer
│   ├── auth.py                 # Login, signup, logout blueprint (auth_bp)
│   └── admin.py                # Admin dashboard & order management blueprint (admin_bp)
├── static/
│   ├── css/
│   │   ├── style.css           # Storefront custom styling
│   │   └── admin.css           # Admin panel custom styling
│   ├── images/
│   │   └── default.jpg         # Fallback image when product image is missing
│   └── uploads/
│       └── <product_images>    # Uploaded product photos
└── templates/
    ├── base.html               # Master layout, announcement bar, navbar, search, footer
    ├── index.html              # Home page (latest 4 products)
    ├── shop.html               # All products & search results
    ├── product.html            # Product details, size selector, size chart modal
    ├── cart.html               # Shopping cart view
    ├── checkout.html           # Checkout form & payment method selection
    ├── profile.html            # Customer profile & order history
    └── invoice.html            # Printable order invoice

Database Schema (models.py)

Model

Key Columns & Relationships

User

id (PK), email (Unique), password, is_admin (Bool). Has relationships to CartItem (cascade='all, delete-orphan') and Order.

Product

id (PK), name, price (Float), stock (Int), description (Text), image_url (comma-separated filenames, default 'default.jpg').

CartItem

id (PK), user_id (FK user.id), product_id (FK product.id), size (default 'L'), quantity (Int, default 1).

Order

id (PK), user_id (FK user.id), full_name, phone, address, total_amount, payment_method (default 'COD'), transaction_id, status (default 'Pending Verification'), created_at. Has relationship to OrderItem.

OrderItem

id (PK), order_id (FK order.id), product_id (FK product.id), size, quantity, price.

Routes & Endpoints (app.py & Blueprints)

Route

Method

Auth

Description

/

GET

Public

Home page with latest 4 products

/shop

GET

Public

Full product catalog

/product/<int:id>

GET

Public

Individual product details & size guide

/search?q=<query>

GET

Public

Search products by name or description

/profile

GET

Login

Customer profile & order history

/cancel_order/<int:order_id>

POST

Login

Cancel pending order & restore stock

/order/<int:order_id>/invoice

GET

Login / Admin

Printable order invoice

/add_to_cart/<int:product_id>

POST

Login

Add product with size & quantity to cart

/cart

GET

Login

View shopping cart & total

/update_cart/<int:item_id>/<action>

GET

Login

Increase/decrease cart item quantity

/remove_from_cart/<int:item_id>

GET

Login

Remove item from cart

/checkout

GET, POST

Login

Place order (COD / WhatsApp / TXN ID)

auth_bp (routes/auth.py)

Various

Public/Login

Login, Signup, Logout routes

admin_bp (routes/admin.py)

Various

Admin

Admin dashboard, catalog & order management

Environment Variables (.env & config.py)

Create a .env file in the root folder (square & co/.env):

SECRET_KEY=replace_with_a_strong_random_secret_key
DATABASE_URI=sqlite:///square.db
RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret

If DATABASE_URI is not set in .env, config.py defaults to sqlite:///instance/square.db.

Never commit your real .env file to GitHub.

Step-by-Step Local Setup

Clone or open the project folder:

cd "square & co"

Create and activate a virtual environment:

python -m venv venv

Windows (PowerShell):

.\venv\Scripts\Activate.ps1

macOS / Linux:

source venv/bin/activate

Install required Python packages:

pip install flask flask-sqlalchemy flask-login python-dotenv

Create .env: Add the environment variables listed in the section above.

Run the server:

python app.py

On first run, db.create_all() automatically creates the SQLite tables inside instance/square.db.

Open in browser: Navigate to http://127.0.0.1:5000.

Push to GitHub Instructions

# 1. Initialize git (first time only)
git init

# 2. Stage all project files (respecting .gitignore)
git add .

# 3. Commit your changes
git commit -m "Initial commit: SQUARE & CO. Flask e-commerce platform"

# 4. Link your GitHub repository (first time only)
git remote add origin https://github.com/<your-username>/<your-repo-name>.git

# 5. Push to GitHub
git branch -M main
git push -u origin main

.gitignore Template

Save this as .gitignore in your project root before pushing:

.env
venv/
__pycache__/
*.pyc
instance/
.vscode/
