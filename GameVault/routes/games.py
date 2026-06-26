"""
Games Routes - GameVault
Store, Game Detail, Filter, Sort, Pagination
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, request, jsonify, abort
from models.game import Game, Screenshot, GameFeature
from models.order import Review, Wishlist, Cart
# pyrefly: ignore [missing-import]
from flask_login import current_user
# pyrefly: ignore [missing-import]
from sqlalchemy import or_

games_bp = Blueprint('games', __name__)

GENRES = ['Action', 'Action RPG', 'FPS', 'Sports', 'Action Adventure', 'Strategy', 'Racing', 'Indie', 'Simulation', 'RPG']


@games_bp.route('/')
def store():
    """Main game store page with filters and pagination."""
    genre = request.args.get('genre', '')
    sort = request.args.get('sort', 'popular')
    min_price = request.args.get('min_price', 0, type=float)
    max_price = request.args.get('max_price', 200, type=float)
    is_free = request.args.get('free', False, type=bool)
    on_sale = request.args.get('sale', False, type=bool)
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '').strip()

    games_query = Game.query.filter_by(is_active=True)

    if query:
        games_query = games_query.filter(
            or_(
                Game.title.ilike(f'%{query}%'),
                Game.genre.ilike(f'%{query}%'),
                Game.developer.ilike(f'%{query}%')
            )
        )

    if genre:
        games_query = games_query.filter(Game.genre.ilike(f'%{genre}%'))

    if is_free:
        games_query = games_query.filter(Game.is_free == True)

    if on_sale:
        games_query = games_query.filter(Game.discount > 0)

    if min_price > 0 or max_price < 200:
        games_query = games_query.filter(
            Game.price >= min_price,
            Game.price <= max_price
        )

    sort_map = {
        'popular': Game.total_sales.desc(),
        'price_low': Game.price.asc(),
        'price_high': Game.price.desc(),
        'rating': Game.rating_avg.desc(),
        'newest': Game.release_date.desc(),
        'discount': Game.discount.desc(),
        'title': Game.title.asc()
    }
    games_query = games_query.order_by(sort_map.get(sort, Game.total_sales.desc()))

    pagination = games_query.paginate(page=page, per_page=12, error_out=False)

    return render_template('store.html',
        games=pagination.items,
        pagination=pagination,
        genres=GENRES,
        selected_genre=genre,
        selected_sort=sort,
        min_price=min_price,
        max_price=max_price,
        search_query=query,
        page_title='Game Store'
    )


@games_bp.route('/<slug>')
def detail(slug):
    """Game detail page."""
    game = Game.query.filter_by(slug=slug, is_active=True).first_or_404()

    reviews = Review.query.filter_by(game_id=game.id).order_by(Review.created_at.desc()).limit(10).all()
    screenshots = Screenshot.query.filter_by(game_id=game.id).order_by(Screenshot.sort_order).all()
    features = GameFeature.query.filter_by(game_id=game.id).all()

    # Check if in user's wishlist / cart
    in_wishlist = False
    in_cart = False
    user_review = None

    if current_user.is_authenticated:
        in_wishlist = Wishlist.query.filter_by(user_id=current_user.id, game_id=game.id).first() is not None
        in_cart = Cart.query.filter_by(user_id=current_user.id, game_id=game.id).first() is not None
        user_review = Review.query.filter_by(user_id=current_user.id, game_id=game.id).first()

    # Related games - same genre
    related = Game.query.filter(
        Game.genre == game.genre,
        Game.id != game.id,
        Game.is_active == True
    ).limit(4).all()

    return render_template('game_detail.html',
        game=game,
        reviews=reviews,
        screenshots=screenshots,
        features=features,
        related_games=related,
        in_wishlist=in_wishlist,
        in_cart=in_cart,
        user_review=user_review
    )


@games_bp.route('/api/filter')
def api_filter():
    """AJAX endpoint for filtering games."""
    genre = request.args.get('genre', '')
    sort = request.args.get('sort', 'popular')
    on_sale = request.args.get('sale', 'false') == 'true'
    page = request.args.get('page', 1, type=int)

    q = Game.query.filter_by(is_active=True)
    if genre:
        q = q.filter(Game.genre.ilike(f'%{genre}%'))
    if on_sale:
        q = q.filter(Game.discount > 0)

    sort_map = {
        'popular': Game.total_sales.desc(),
        'price_low': Game.price.asc(),
        'price_high': Game.price.desc(),
        'rating': Game.rating_avg.desc(),
        'newest': Game.release_date.desc(),
    }
    q = q.order_by(sort_map.get(sort, Game.total_sales.desc()))

    pagination = q.paginate(page=page, per_page=12, error_out=False)
    games = [{
        'id': g.id,
        'title': g.title,
        'slug': g.slug,
        'genre': g.genre,
        'price': g.price,
        'discount': g.discount,
        'discounted_price': g.get_discounted_price(),
        'image': g.image,
        'rating_avg': g.rating_avg,
        'rating_count': g.rating_count,
        'is_free': g.is_free,
        'developer': g.developer
    } for g in pagination.items]

    return jsonify({
        'games': games,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page
    })
