from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required
from models import db, User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login.', 'danger')
            return redirect(url_for('auth.login'))

        hashed_password = generate_password_hash(password)
        new_user = User(email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        return redirect(url_for('index'))

    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form.get('email').strip()
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False

        # 1. Pehle check karein ki Admin ID & Password hai ya nahi
        admin_user = current_app.config.get('ADMIN_USERNAME', 'SQUARE1999')
        admin_pass = current_app.config.get('ADMIN_PASSWORD', 'Square@1999')

        if identifier == admin_user and password == admin_pass:
            session['admin_logged_in'] = True
            return redirect(url_for('admin.dashboard'))

        # 2. Warna Customer Email se login karein
        user = User.query.filter_by(email=identifier.lower()).first()
        if user and check_password_hash(user.password, password):
            login_user(user, remember=remember)
            return redirect(url_for('index'))
        else:
            flash('Invalid Email/ID or Password!', 'danger')

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))