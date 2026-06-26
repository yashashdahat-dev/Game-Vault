"""
Admin Routes - GameVault
Admin dashboard, game management, user management, order management
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, abort
# pyrefly: ignore [missing-import]
from flask_login import login_required, current_user
from models.user import User
from models.game import Game, Screenshot, GameFeature
from models.order import Order, OrderItem, Review, Coupon
from app import db
from functools import wraps
from datetime import datetime, timedelta
# pyrefly: ignore [missing-import]
from sqlalchemy import func
import os

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator to restrict access to admins only."""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/')
@admin_required
def dashboard():
    """Admin dashboard with analytics."""
    total_users = User.query.count()
    total_games = Game.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(func.sum(Order.final_amount)).scalar() or 0

    # Recent orders
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()

    # Top selling games
    top_games = Game.query.order_by(Game.total_sales.desc()).limit(5).all()

    # Revenue last 7 days
    revenue_data = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_revenue = db.session.query(func.sum(Order.final_amount)).filter(
            func.date(Order.created_at) == day.date()
        ).scalar() or 0
        revenue_data.append({
            'date': day.strftime('%b %d'),
            'revenue': float(day_revenue)
        })

    # New users last 7 days
    new_users = User.query.filter(
        User.created_at >= datetime.utcnow() - timedelta(days=7)
    ).count()

    return render_template('admin/dashboard.html',
        total_users=total_users,
        total_games=total_games,
        total_orders=total_orders,
        total_revenue=round(total_revenue, 2),
        recent_orders=recent_orders,
        top_games=top_games,
        revenue_data=revenue_data,
        new_users=new_users
    )


# ─── GAME MANAGEMENT ─────────────────────────────────────────────────────────

@admin_bp.route('/games')
@admin_required
def games():
    page = request.args.get('page', 1, type=int)
    games = Game.query.order_by(Game.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/games.html', games=games)


@admin_bp.route('/games/add', methods=['GET', 'POST'])
@admin_required
def add_game():
    if request.method == 'POST':
        data = request.form

        import re
        slug = re.sub(r'[^a-z0-9]+', '-', data.get('title', '').lower()).strip('-')
        existing = Game.query.filter_by(slug=slug).first()
        if existing:
            slug = f"{slug}-{Game.query.count() + 1}"

        game = Game(
            title=data.get('title'),
            slug=slug,
            description=data.get('description'),
            short_description=data.get('short_description', ''),
            genre=data.get('genre'),
            genre_tags=data.get('genre_tags', ''),
            developer=data.get('developer', ''),
            publisher=data.get('publisher', ''),
            price=float(data.get('price', 0)),
            discount=int(data.get('discount', 0)),
            trailer_url=data.get('trailer_url', ''),
            is_featured=bool(data.get('is_featured')),
            is_trending=bool(data.get('is_trending')),
            is_new_release=bool(data.get('is_new_release')),
            is_top_seller=bool(data.get('is_top_seller')),
            is_free=bool(data.get('is_free')),
            req_os=data.get('req_os', 'Windows 10'),
            req_processor=data.get('req_processor', ''),
            req_memory=data.get('req_memory', ''),
            req_graphics=data.get('req_graphics', ''),
            req_storage=data.get('req_storage', ''),
        )

        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file.filename:
                # pyrefly: ignore [missing-import]
                from flask import current_app
                filename = f"{slug}_{file.filename}"
                path = os.path.join(current_app.static_folder, 'images', 'games', filename)
                file.save(path)
                game.image = filename

        db.session.add(game)
        db.session.commit()
        flash('Game added successfully!', 'success')
        return redirect(url_for('admin.games'))

    return render_template('admin/add_edit_game.html', game=None)


@admin_bp.route('/games/edit/<int:game_id>', methods=['GET', 'POST'])
@admin_required
def edit_game(game_id):
    game = Game.query.get_or_404(game_id)

    if request.method == 'POST':
        data = request.form
        game.title = data.get('title', game.title)
        game.description = data.get('description', game.description)
        game.short_description = data.get('short_description', game.short_description)
        game.genre = data.get('genre', game.genre)
        game.genre_tags = data.get('genre_tags', game.genre_tags)
        game.developer = data.get('developer', game.developer)
        game.publisher = data.get('publisher', game.publisher)
        game.price = float(data.get('price', game.price))
        game.discount = int(data.get('discount', game.discount))
        game.trailer_url = data.get('trailer_url', game.trailer_url)
        game.is_featured = 'is_featured' in data
        game.is_trending = 'is_trending' in data
        game.is_new_release = 'is_new_release' in data
        game.is_top_seller = 'is_top_seller' in data
        game.is_free = 'is_free' in data

        if 'image' in request.files:
            file = request.files['image']
            if file.filename:
                # pyrefly: ignore [missing-import]
                from flask import current_app
                filename = f"{game.slug}_{file.filename}"
                path = os.path.join(current_app.static_folder, 'images', 'games', filename)
                file.save(path)
                game.image = filename

        db.session.commit()
        flash('Game updated!', 'success')
        return redirect(url_for('admin.games'))

    return render_template('admin/add_edit_game.html', game=game)


@admin_bp.route('/games/delete/<int:game_id>', methods=['POST'])
@admin_required
def delete_game(game_id):
    game = Game.query.get_or_404(game_id)
    db.session.delete(game)
    db.session.commit()
    return jsonify({'success': True, 'message': f'{game.title} deleted.'})


# ─── USER MANAGEMENT ─────────────────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('q', '')
    q = User.query
    if search:
        q = q.filter(User.username.ilike(f'%{search}%') | User.email.ilike(f'%{search}%'))
    users = q.order_by(User.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/users/suspend/<int:user_id>', methods=['POST'])
@admin_required
def suspend_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_suspended = not user.is_suspended
    db.session.commit()
    status = 'suspended' if user.is_suspended else 'reactivated'
    return jsonify({'success': True, 'message': f'User {status}.', 'suspended': user.is_suspended})


@admin_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        return jsonify({'success': False, 'message': 'Cannot delete yourself.'})
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': True, 'message': 'User deleted.'})


# ─── ORDER MANAGEMENT ────────────────────────────────────────────────────────

@admin_bp.route('/orders')
@admin_required
def orders():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    q = Order.query
    if status:
        q = q.filter_by(status=status)
    orders = q.order_by(Order.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/orders.html', orders=orders, selected_status=status)


@admin_bp.route('/orders/update-status', methods=['POST'])
@admin_required
def update_order_status():
    data = request.get_json() if request.is_json else request.form
    order_id = int(data.get('order_id', 0))
    new_status = data.get('status', '')
    order = Order.query.get_or_404(order_id)
    order.status = new_status
    db.session.commit()
    return jsonify({'success': True, 'message': f'Order #{order.id} status updated to {new_status}.'})


@admin_bp.route('/api/analytics')
@admin_required
def analytics_api():
    """JSON analytics for Chart.js."""
    total_revenue = db.session.query(func.sum(Order.final_amount)).scalar() or 0
    total_orders = Order.query.count()
    total_users = User.query.count()
    top_games = [{'title': g.title, 'sales': g.total_sales} for g in
                 Game.query.order_by(Game.total_sales.desc()).limit(5).all()]

    revenue_by_day = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_rev = db.session.query(func.sum(Order.final_amount)).filter(
            func.date(Order.created_at) == day.date()
        ).scalar() or 0
        revenue_by_day.append({'date': day.strftime('%b %d'), 'revenue': float(day_rev)})

    return jsonify({
        'total_revenue': float(total_revenue),
        'total_orders': total_orders,
        'total_users': total_users,
        'top_games': top_games,
        'revenue_by_day': revenue_by_day
    })
