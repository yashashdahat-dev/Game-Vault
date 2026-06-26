"""
GameVault - Main Flask Application
A premium gaming marketplace inspired by Epic Games Store
"""

# pyrefly: ignore [missing-import]
from flask import Flask, render_template, redirect, url_for, session
# pyrefly: ignore [missing-import]
from flask_sqlalchemy import SQLAlchemy
# pyrefly: ignore [missing-import]
from flask_login import LoginManager
from config import config
import os

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()


def create_app(config_name='default'):
    """Application factory pattern."""
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.static_folder, 'images', 'games'), exist_ok=True)

    # Initialize extensions with app
    db.init_app(app)
    
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # Register blueprints
    # pyrefly: ignore [missing-import]
    from routes.auth import auth_bp
    # pyrefly: ignore [missing-import]
    from routes.games import games_bp
    # pyrefly: ignore [missing-import]
    from routes.cart import cart_bp
    # pyrefly: ignore [missing-import]
    from routes.orders import orders_bp
    # pyrefly: ignore [missing-import]
    from routes.wishlist import wishlist_bp
    # pyrefly: ignore [missing-import]
    from routes.reviews import reviews_bp
    # pyrefly: ignore [missing-import]
    from routes.admin import admin_bp
    # pyrefly: ignore [missing-import]
    from routes.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(games_bp, url_prefix='/games')
    app.register_blueprint(cart_bp, url_prefix='/cart')
    app.register_blueprint(orders_bp, url_prefix='/orders')
    app.register_blueprint(wishlist_bp, url_prefix='/wishlist')
    app.register_blueprint(reviews_bp, url_prefix='/reviews')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # User loader for Flask-Login
    from models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Context processors - make these available in all templates
    @app.context_processor
    # pyrefly: ignore [missing-import]
    def inject_globals():
        # pyrefly: ignore [missing-import]
        from models.cart import Cart
        # pyrefly: ignore [missing-import]
        from models.wishlist import Wishlist
        # pyrefly: ignore [missing-import]
        from flask_login import current_user
        
        cart_count = 0
        wishlist_count = 0
        
        if current_user.is_authenticated:
            cart_count = Cart.query.filter_by(user_id=current_user.id).count()
            wishlist_count = Wishlist.query.filter_by(user_id=current_user.id).count()
        
        return {
            'cart_count': cart_count,
            'wishlist_count': wishlist_count,
            'site_name': 'GameVault',
            'current_year': 2024
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template('errors/500.html'), 500

    # Create all tables
    with app.app_context():
        db.create_all()
        # Run seed data if DB is empty
        _seed_if_empty()

    return app


def _seed_if_empty():
    """Seed database with initial data if empty."""
    from models.user import User
    # pyrefly: ignore [missing-import]
    from models.game import Game
    
    if User.query.count() == 0:
        try:
            # pyrefly: ignore [missing-import]
            from database.seed_data import seed_database
            seed_database()
        except Exception as e:
            print(f"Seeding skipped: {e}")


# Create and run the app
app = create_app('development')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
