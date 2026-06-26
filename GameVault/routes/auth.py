"""
Authentication Routes - GameVault
Login, Register, Logout, Forgot Password
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, redirect, url_for, request, flash, session, jsonify
# pyrefly: ignore [missing-import]
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User
from app import db
from datetime import datetime
import re

auth_bp = Blueprint('auth', __name__)


def is_valid_email(email):
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None


def is_strong_password(password):
    """At least 6 chars."""
    return len(password) >= 6


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        remember = data.get('remember', False)

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            msg = 'Invalid email or password.'
            if request.is_json:
                return jsonify({'success': False, 'message': msg}), 401
            flash(msg, 'danger')
            return render_template('login.html')

        if user.is_suspended:
            msg = 'Your account has been suspended. Contact support.'
            if request.is_json:
                return jsonify({'success': False, 'message': msg}), 403
            flash(msg, 'danger')
            return render_template('login.html')

        login_user(user, remember=bool(remember))
        user.last_login = datetime.utcnow()
        db.session.commit()

        next_page = request.args.get('next')
        if request.is_json:
            return jsonify({'success': True, 'redirect': next_page or url_for('main.index')})

        flash(f'Welcome back, {user.username}! 🎮', 'success')
        return redirect(next_page or url_for('main.index'))

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        username = data.get('username', '').strip()
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        confirm = data.get('confirm_password', '')

        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        if not is_valid_email(email):
            errors.append('Please enter a valid email address.')
        if not is_strong_password(password):
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            if request.is_json:
                return jsonify({'success': False, 'errors': errors}), 400
            for err in errors:
                flash(err, 'danger')
            return render_template('register.html')

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        if request.is_json:
            return jsonify({'success': True, 'redirect': url_for('main.index')})

        flash('Account created! Welcome to GameVault! 🎮', 'success')
        return redirect(url_for('main.index'))

    return render_template('register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()

        # Always show success (security best practice)
        msg = 'If that email is registered, you\'ll receive a reset link shortly.'
        if request.is_json:
            return jsonify({'success': True, 'message': msg})
        flash(msg, 'info')
        return render_template('forgot_password.html')

    return render_template('forgot_password.html')


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        current_user.first_name = data.get('first_name', current_user.first_name)
        current_user.last_name = data.get('last_name', current_user.last_name)
        current_user.phone = data.get('phone', current_user.phone)
        db.session.commit()

        if request.is_json:
            return jsonify({'success': True, 'message': 'Profile updated!'})
        flash('Profile updated!', 'success')

    return redirect(url_for('auth.dashboard'))


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json() if request.is_json else request.form
    old_pw = data.get('old_password', '')
    new_pw = data.get('new_password', '')

    if not current_user.check_password(old_pw):
        return jsonify({'success': False, 'message': 'Current password is incorrect.'}), 400

    if not is_strong_password(new_pw):
        return jsonify({'success': False, 'message': 'New password must be at least 6 characters.'}), 400

    current_user.set_password(new_pw)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Password changed successfully!'})


@auth_bp.route('/dashboard')
@login_required
def dashboard():
    from models.order import Order, Wishlist
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).limit(10).all()
    wishlist = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', orders=orders, wishlist=wishlist)
