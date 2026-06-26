"""
Orders, Wishlist, Reviews Routes - GameVault
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
# pyrefly: ignore [missing-import]
from flask_login import login_required, current_user
from models.order import Order, OrderItem, Cart, Wishlist, Review, Coupon
from models.game import Game
from models.user import User
from app import db
from datetime import datetime

orders_bp = Blueprint('orders', __name__)
wishlist_bp = Blueprint('wishlist', __name__)
reviews_bp = Blueprint('reviews', __name__)

# ─── ORDERS ──────────────────────────────────────────────────────────────────

@orders_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = Cart.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('Your cart is empty!', 'warning')
        return redirect(url_for('cart.view_cart'))

    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form

        subtotal = 0
        for item in cart_items:
            game = Game.query.get(item.game_id)
            if game:
                subtotal += game.get_discounted_price() * item.quantity

        # Apply coupon
        discount_amount = 0
        coupon_code = data.get('coupon_code', '').strip().upper()
        if coupon_code:
            coupon = Coupon.query.filter_by(code=coupon_code).first()
            if coupon and coupon.is_valid():
                discount_amount = round(subtotal * coupon.discount_percent / 100, 2)
                coupon.used_count += 1

        # pyrefly: ignore [missing-import]
        from flask import current_app
        tax_rate = current_app.config.get('TAX_RATE', 0.18)
        tax = round((subtotal - discount_amount) * tax_rate, 2)
        final = round(subtotal - discount_amount + tax, 2)

        order = Order(
            user_id=current_user.id,
            total_amount=subtotal,
            discount_amount=discount_amount,
            tax_amount=tax,
            final_amount=final,
            status='completed',
            payment_method=data.get('payment_method', 'card'),
            payment_status='paid',
            coupon_code=coupon_code,
            billing_name=data.get('billing_name', current_user.get_full_name()),
            billing_email=data.get('billing_email', current_user.email),
            billing_phone=data.get('billing_phone', ''),
            billing_address=data.get('billing_address', ''),
            billing_city=data.get('billing_city', ''),
            billing_state=data.get('billing_state', ''),
            billing_zip=data.get('billing_zip', ''),
            billing_country=data.get('billing_country', 'India'),
        )
        db.session.add(order)
        db.session.flush()

        for item in cart_items:
            game = Game.query.get(item.game_id)
            if game:
                oi = OrderItem(
                    order_id=order.id,
                    game_id=item.game_id,
                    price=game.get_discounted_price(),
                    quantity=item.quantity
                )
                db.session.add(oi)
                game.total_sales += item.quantity

        # Clear cart
        Cart.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()

        if request.is_json:
            return jsonify({'success': True, 'order_id': order.id, 'redirect': url_for('orders.order_success', order_id=order.id)})
        return redirect(url_for('orders.order_success', order_id=order.id))

    # GET - show checkout page
    cart_games = []
    subtotal = 0
    for item in cart_items:
        game = Game.query.get(item.game_id)
        if game:
            price = game.get_discounted_price()
            subtotal += price * item.quantity
            cart_games.append({'item': item, 'game': game, 'price': price})

    # pyrefly: ignore [missing-import]
    from flask import current_app
    tax = round(subtotal * current_app.config.get('TAX_RATE', 0.18), 2)
    total = round(subtotal + tax, 2)

    return render_template('checkout.html',
        cart_games=cart_games,
        subtotal=round(subtotal, 2),
        tax=tax,
        total=total
    )


@orders_bp.route('/success/<int:order_id>')
@login_required
def order_success(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    return render_template('order_success.html', order=order)


@orders_bp.route('/history')
@login_required
def history():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('order_history.html', orders=orders)


# ─── WISHLIST ─────────────────────────────────────────────────────────────────

@wishlist_bp.route('/')
@login_required
def view_wishlist():
    items = Wishlist.query.filter_by(user_id=current_user.id).order_by(Wishlist.added_at.desc()).all()
    games = [{'item': i, 'game': Game.query.get(i.game_id)} for i in items]
    return render_template('wishlist.html', wish_games=games)


@wishlist_bp.route('/add', methods=['POST'])
@login_required
def add_to_wishlist():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))
    game = Game.query.get_or_404(game_id)

    existing = Wishlist.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if existing:
        # Toggle: remove if already there
        db.session.delete(existing)
        db.session.commit()
        count = Wishlist.query.filter_by(user_id=current_user.id).count()
        return jsonify({'success': True, 'message': 'Removed from wishlist.', 'in_wishlist': False, 'wishlist_count': count})

    w = Wishlist(user_id=current_user.id, game_id=game_id)
    db.session.add(w)
    db.session.commit()

    count = Wishlist.query.filter_by(user_id=current_user.id).count()
    return jsonify({'success': True, 'message': f'{game.title} added to wishlist!', 'in_wishlist': True, 'wishlist_count': count})


@wishlist_bp.route('/remove', methods=['POST'])
@login_required
def remove_from_wishlist():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))

    item = Wishlist.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()

    count = Wishlist.query.filter_by(user_id=current_user.id).count()
    return jsonify({'success': True, 'message': 'Removed from wishlist.', 'wishlist_count': count})


@wishlist_bp.route('/move-to-cart', methods=['POST'])
@login_required
def move_to_cart():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))

    # Remove from wishlist
    w = Wishlist.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if w:
        db.session.delete(w)

    # Add to cart if not already there
    existing = Cart.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if not existing:
        db.session.add(Cart(user_id=current_user.id, game_id=game_id, quantity=1))

    db.session.commit()
    cart_count = Cart.query.filter_by(user_id=current_user.id).count()
    return jsonify({'success': True, 'message': 'Moved to cart!', 'cart_count': cart_count})


# ─── REVIEWS ─────────────────────────────────────────────────────────────────

@reviews_bp.route('/add', methods=['POST'])
@login_required
def add_review():
    data = request.get_json() if request.is_json else request.form
    game_id = int(data.get('game_id', 0))
    rating = int(data.get('rating', 0))
    comment = data.get('comment', '').strip()
    title = data.get('title', '').strip()

    if not (1 <= rating <= 5):
        return jsonify({'success': False, 'message': 'Rating must be between 1 and 5.'}), 400
    if len(comment) < 10:
        return jsonify({'success': False, 'message': 'Review must be at least 10 characters.'}), 400

    game = Game.query.get_or_404(game_id)

    existing = Review.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if existing:
        existing.rating = rating
        existing.comment = comment
        existing.title = title
        existing.updated_at = datetime.utcnow()
    else:
        review = Review(user_id=current_user.id, game_id=game_id,
                        rating=rating, comment=comment, title=title)
        db.session.add(review)

    # Recalculate avg rating
    db.session.flush()
    reviews = Review.query.filter_by(game_id=game_id).all()
    game.rating_avg = round(sum(r.rating for r in reviews) / len(reviews), 1)
    game.rating_count = len(reviews)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Review submitted!', 'rating_avg': game.rating_avg})


@reviews_bp.route('/delete', methods=['POST'])
@login_required
def delete_review():
    data = request.get_json() if request.is_json else request.form
    review_id = int(data.get('review_id', 0))
    review = Review.query.get_or_404(review_id)

    if review.user_id != current_user.id and not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Unauthorized.'}), 403

    game = Game.query.get(review.game_id)
    db.session.delete(review)
    db.session.flush()

    if game:
        reviews = Review.query.filter_by(game_id=game.id).all()
        if reviews:
            game.rating_avg = round(sum(r.rating for r in reviews) / len(reviews), 1)
            game.rating_count = len(reviews)
        else:
            game.rating_avg = 0
            game.rating_count = 0

    db.session.commit()
    return jsonify({'success': True, 'message': 'Review deleted.'})
