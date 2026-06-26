"""
Cart Routes - GameVault
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
# pyrefly: ignore [missing-import]
from flask_login import login_required, current_user
from models.order import Cart, Coupon
from models.game import Game
from app import db

cart_bp = Blueprint('cart', __name__)


@cart_bp.route('/')
@login_required
def view_cart():
    items = Cart.query.filter_by(user_id=current_user.id).all()
    cart_games = []
    subtotal = 0

    for item in items:
        game = Game.query.get(item.game_id)
        if game:
            price = game.get_discounted_price()
            subtotal += price * item.quantity
            cart_games.append({'item': item, 'game': game, 'price': price})

    # pyrefly: ignore [missing-import]
    from flask import current_app
    tax_rate = current_app.config.get('TAX_RATE', 0.18)
    tax = round(subtotal * tax_rate, 2)
    total = round(subtotal + tax, 2)

    return render_template('cart.html',
        cart_games=cart_games,
        subtotal=round(subtotal, 2),
        tax=tax,
        total=total
    )


@cart_bp.route('/add', methods=['POST'])
@login_required
def add_to_cart():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))
    game = Game.query.get_or_404(game_id)

    existing = Cart.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if existing:
        return jsonify({'success': False, 'message': 'Game already in cart!', 'in_cart': True})

    cart_item = Cart(user_id=current_user.id, game_id=game_id, quantity=1)
    db.session.add(cart_item)
    db.session.commit()

    count = Cart.query.filter_by(user_id=current_user.id).count()
    return jsonify({'success': True, 'message': f'{game.title} added to cart!', 'cart_count': count})


@cart_bp.route('/remove', methods=['POST'])
@login_required
def remove_from_cart():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))

    item = Cart.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()

    count = Cart.query.filter_by(user_id=current_user.id).count()
    return jsonify({'success': True, 'message': 'Item removed from cart.', 'cart_count': count})


@cart_bp.route('/apply-coupon', methods=['POST'])
@login_required
def apply_coupon():
    data = request.get_json() if request.is_json else request.form
    code = data.get('code', '').strip().upper()

    coupon = Coupon.query.filter_by(code=code).first()
    if not coupon or not coupon.is_valid():
        return jsonify({'success': False, 'message': 'Invalid or expired coupon code.'})

    return jsonify({
        'success': True,
        'message': f'Coupon applied! {coupon.discount_percent}% off',
        'discount_percent': coupon.discount_percent
    })


@cart_bp.route('/count')
@login_required
def cart_count():
    count = Cart.query.filter_by(user_id=current_user.id).count()
    return jsonify({'count': count})
