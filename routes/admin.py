import os
from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from flask_login import login_required, current_user, logout_user
from werkzeug.utils import secure_filename
from models import db, Product, Order

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def is_admin_authenticated():
    return bool(session.get('admin_logged_in')) or bool(
        getattr(current_user, 'is_authenticated', False) and getattr(current_user, 'is_admin', False)
    )

def save_images(files):
    saved_filenames = []
    upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)

    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(upload_folder, filename))
            saved_filenames.append(filename)

    return ','.join(saved_filenames) if saved_filenames else 'default.jpg'

@admin_bp.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    if getattr(current_user, 'is_authenticated', False) and getattr(current_user, 'is_admin', False):
        logout_user()
    return redirect(url_for('index'))

@admin_bp.route('/dashboard')
def dashboard():
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    products = Product.query.order_by(Product.id.desc()).all()
    total_orders = Order.query.count()
    return render_template('admin/dashboard.html', products=products, total_orders=total_orders)

@admin_bp.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form.get('name')
        price = float(request.form.get('price', 0))
        stock = int(request.form.get('stock', 0))
        description = request.form.get('description', '')
        files = request.files.getlist('images')
        image_url = save_images(files)

        new_product = Product(
            name=name,
            price=price,
            stock=stock,
            description=description,
            image_url=image_url
        )
        db.session.add(new_product)
        db.session.commit()
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/add_product.html')

@admin_bp.route('/edit_product/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        product.name = request.form.get('name')
        product.price = float(request.form.get('price', 0))
        product.stock = int(request.form.get('stock', 0))
        product.description = request.form.get('description', '')

        files = request.files.getlist('images')
        if files and any(f.filename for f in files):
            product.image_url = save_images(files)

        db.session.commit()
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/edit_product.html', product=product)

@admin_bp.route('/delete_product/<int:id>')
def delete_product(id):
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/orders')
def orders():
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    status_filter = request.args.get('status', 'All').strip()
    search_query = request.args.get('q', '').strip()

    query = Order.query

    if status_filter and status_filter != 'All':
        query = query.filter(Order.status == status_filter)

    if search_query:
        clean_id = search_query.upper().replace('#SQ-', '').replace('SQ-', '').lstrip('0')
        filters = [
            Order.full_name.ilike(f"%{search_query}%"),
            Order.phone.ilike(f"%{search_query}%"),
            Order.transaction_id.ilike(f"%{search_query}%"),
            Order.payment_method.ilike(f"%{search_query}%")
        ]
        if clean_id.isdigit():
            filters.append(Order.id == int(clean_id))
        query = query.filter(db.or_(*filters))

    filtered_orders = query.order_by(Order.created_at.desc()).all()

    return render_template(
        'admin/orders.html',
        orders=filtered_orders,
        status_filter=status_filter or 'All',
        search_query=search_query
    )

@admin_bp.route('/update_order_status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if not is_admin_authenticated():
        return redirect(url_for('index'))

    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    if new_status:
        if new_status == 'Cancelled' and order.status != 'Cancelled':
            for item in order.items:
                if item.product:
                    item.product.stock = (item.product.stock or 0) + item.quantity
        order.status = new_status
        db.session.commit()

    return redirect(url_for('admin.orders'))