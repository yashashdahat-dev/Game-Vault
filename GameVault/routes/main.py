"""
Main Routes - GameVault
Home page, contact, search
"""
# pyrefly: ignore [missing-import]
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
# pyrefly: ignore [missing-import]
from models.game import Game
# pyrefly: ignore [missing-import]
from models.order import Review
# pyrefly: ignore [missing-import]
from sqlalchemy import or_, func

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Home page with featured games, carousels, and sections."""
    featured = Game.query.filter_by(is_featured=True, is_active=True).limit(5).all()
    trending = Game.query.filter_by(is_trending=True, is_active=True).limit(8).all()
    new_releases = Game.query.filter_by(is_new_release=True, is_active=True).limit(8).all()
    top_sellers = Game.query.filter_by(is_top_seller=True, is_active=True).limit(8).all()
    free_games = Game.query.filter_by(is_free=True, is_active=True).limit(4).all()
    all_games = Game.query.filter_by(is_active=True).limit(10).all()

    # If no free games, show the cheapest ones as "on offer"
    if not free_games:
        free_games = Game.query.filter_by(is_active=True).filter(Game.discount >= 40).limit(4).all()

    return render_template('index.html',
        featured_games=featured,
        trending_games=trending,
        new_releases=new_releases,
        top_sellers=top_sellers,
        free_games=free_games,
        all_games=all_games
    )


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        # In a real app, send email here
        return jsonify({'success': True, 'message': 'Message sent! We\'ll get back to you shortly.'})
    return render_template('contact.html')


@main_bp.route('/search')
def search():
    query = request.args.get('q', '').strip()
    genre = request.args.get('genre', '')
    sort = request.args.get('sort', 'relevance')
    page = request.args.get('page', 1, type=int)

    games_query = Game.query.filter_by(is_active=True)

    if query:
        games_query = games_query.filter(
            or_(
                Game.title.ilike(f'%{query}%'),
                Game.description.ilike(f'%{query}%'),
                Game.genre.ilike(f'%{query}%'),
                Game.developer.ilike(f'%{query}%')
            )
        )

    if genre:
        games_query = games_query.filter(Game.genre.ilike(f'%{genre}%'))

    if sort == 'price_low':
        games_query = games_query.order_by(Game.price.asc())
    elif sort == 'price_high':
        games_query = games_query.order_by(Game.price.desc())
    elif sort == 'rating':
        games_query = games_query.order_by(Game.rating_avg.desc())
    elif sort == 'newest':
        games_query = games_query.order_by(Game.release_date.desc())
    else:
        games_query = games_query.order_by(Game.total_sales.desc())

    pagination = games_query.paginate(page=page, per_page=12, error_out=False)
    games = pagination.items

    genres = ['Action', 'Action RPG', 'FPS', 'Sports', 'Action Adventure', 'Strategy', 'Racing', 'Indie']

    return render_template('store.html',
        games=games,
        pagination=pagination,
        search_query=query,
        selected_genre=genre,
        selected_sort=sort,
        genres=genres,
        page_title=f'Search: {query}' if query else 'Game Store'
    )


@main_bp.route('/api/search')
def api_search():
    """Live search API for autocomplete."""
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify([])

    games = Game.query.filter(
        Game.title.ilike(f'%{query}%'),
        Game.is_active == True
    ).limit(5).all()

    results = [{
        'id': g.id,
        'title': g.title,
        'genre': g.genre,
        'price': g.get_discounted_price(),
        'image': g.image,
        'slug': g.slug
    } for g in games]

    return jsonify(results)
