from urllib.parse import quote
from flask import Flask, render_template, request, redirect, url_for
from config import Config
from models import db, Product, User, CartItem, Order, OrderItem
from flask_login import LoginManager, login_required, current_user

# Blueprints import karein
from routes.auth import auth_bp
from routes.admin import admin_bp

app = Flask(__name__)
app.config.from_object(Config)

# Database aur Login Manager setup
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Navbar mein live Cart Count dikhane ke liye
@app.context_processor
def inject_cart_count():
    if current_user.is_authenticated:
        count = sum(item.quantity for item in current_user.cart_items)
        return dict(cart_count=count)
    return dict(cart_count=0)


# Blueprints register karein
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)


# --- MAIN ROUTES ---

@app.route('/')
def index():
    latest_products = Product.query.order_by(Product.id.desc()).limit(4).all()
    return render_template('index.html', products=latest_products)


@app.route('/shop')
def shop():
    products = Product.query.all()
    return render_template('shop.html', products=products)


@app.route('/product/<int:id>')
def product_detail(id):
    product = Product.query.get_or_404(id)
    images = product.image_url.split(',') if product.image_url else ['default.jpg']
    return render_template('product.html', product=product, images=images)


@app.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        search_term = f"%{query}%"
        products = Product.query.filter(
            (Product.name.ilike(search_term)) |
            (Product.description.ilike(search_term))
        ).all()
    else:
        products = Product.query.all()

    return render_template('shop.html', products=products, search_query=query)


@app.route('/profile')
@login_required
def profile():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('profile.html', user=current_user, orders=orders)


@app.route('/cancel_order/<int:order_id>', methods=['POST'])
@login_required
def cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id == current_user.id and order.status == 'Pending Verification':
        for item in order.items:
            if item.product:
                item.product.stock = (item.product.stock or 0) + item.quantity
        order.status = 'Cancelled'
        db.session.commit()
    return redirect(url_for('profile'))


@app.route('/order/<int:order_id>/invoice')
@login_required
def order_invoice(order_id):
    order = Order.query.get_or_404(order_id)
    is_admin = bool(getattr(current_user, 'is_admin', False))
    if order.user_id != current_user.id and not is_admin:
        return redirect(url_for('profile'))

    items_subtotal = sum((item.price or 0) * (item.quantity or 0) for item in order.items)
    shipping_cost = max(0, (order.total_amount or 0) - items_subtotal)
    return render_template(
        'invoice.html',
        order=order,
        subtotal=items_subtotal,
        shipping=shipping_cost
    )


# --- CART & CHECKOUT ROUTES ---

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    size = request.form.get('size', 'L')
    quantity = int(request.form.get('quantity', 1))

    existing_item = CartItem.query.filter_by(
        user_id=current_user.id,
        product_id=product.id,
        size=size
    ).first()

    if existing_item:
        existing_item.quantity += quantity
    else:
        new_item = CartItem(
            user_id=current_user.id,
            product_id=product.id,
            size=size,
            quantity=quantity
        )
        db.session.add(new_item)

    db.session.commit()
    return redirect(url_for('cart'))


@app.route('/cart')
@login_required
def cart():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in items)
    return render_template('cart.html', items=items, total=total)


@app.route('/update_cart/<int:item_id>/<action>')
@login_required
def update_cart(item_id, action):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id == current_user.id:
        if action == 'increase':
            if item.quantity < item.product.stock:
                item.quantity += 1
        elif action == 'decrease':
            if item.quantity > 1:
                item.quantity -= 1
            else:
                db.session.delete(item)
        db.session.commit()
    return redirect(url_for('cart'))


@app.route('/remove_from_cart/<int:item_id>')
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not items:
        return redirect(url_for('shop'))

    subtotal = sum(item.product.price * item.quantity for item in items)
    shipping = 0 if subtotal >= 1999 else 99
    total = subtotal + shipping

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        payment_method = request.form.get('payment_method', 'COD')
        transaction_id = request.form.get('transaction_id', '').strip()

        status = 'Pending Verification'

        new_order = Order(
            user_id=current_user.id,
            full_name=full_name,
            phone=phone,
            address=address,
            total_amount=total,
            payment_method=payment_method,
            transaction_id=transaction_id if transaction_id else None,
            status=status
        )
        db.session.add(new_order)
        db.session.flush()

        item_lines = []
        for item in items:
            order_item = OrderItem(
                order_id=new_order.id,
                product_id=item.product_id,
                size=item.size,
                quantity=item.quantity,
                price=item.product.price
            )
            db.session.add(order_item)

            if item.product:
                item.product.stock = max(0, (item.product.stock or 0) - item.quantity)

            item_lines.append(f"- {item.product.name} (Size: {item.size}) x {item.quantity} = ₹{item.product.price * item.quantity}")
            db.session.delete(item)

        db.session.commit()

        if payment_method == 'WhatsApp':
            wa_text = (
                f"Hello SQUARE & CO.! New Order #SQ-{new_order.id:04d}\n\n"
                f"*Customer Details:*\n"
                f"Name: {full_name}\n"
                f"Phone: {phone}\n"
                f"Address: {address}\n\n"
                f"*Order Items:*\n" + "\n".join(item_lines) + "\n\n"
                f"*Total Amount:* ₹{total}\n"
                f"Please confirm my order!"
            )
            whatsapp_url = f"https://wa.me/918320124739?text={quote(wa_text)}"
            return redirect(whatsapp_url)

        return redirect(url_for('profile'))

    return render_template('checkout.html', items=items, subtotal=subtotal, shipping=shipping, total=total)


# --- SERVER START ---

if __name__ == '__main__':
    print("Starting SQUARE & CO. Server...")
    with app.app_context():
        db.create_all()
    app.run(debug=True)