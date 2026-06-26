"""
Game Model - GameVault
"""
from app import db
from datetime import datetime


class Game(db.Model):
    __tablename__ = 'games'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    short_description = db.Column(db.String(500), default='')
    genre = db.Column(db.String(100), nullable=False)
    genre_tags = db.Column(db.String(300), default='')  # comma-separated tags
    developer = db.Column(db.String(100), default='')
    publisher = db.Column(db.String(100), default='')
    price = db.Column(db.Float, nullable=False, default=0.0)
    discount = db.Column(db.Integer, default=0)  # percentage 0-100
    image = db.Column(db.String(256), default='default_game.jpg')
    banner_image = db.Column(db.String(256), default='')
    trailer_url = db.Column(db.String(512), default='')
    release_date = db.Column(db.DateTime, default=datetime.utcnow)
    rating_avg = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    is_featured = db.Column(db.Boolean, default=False)
    is_free = db.Column(db.Boolean, default=False)
    is_trending = db.Column(db.Boolean, default=False)
    is_new_release = db.Column(db.Boolean, default=False)
    is_top_seller = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    stock = db.Column(db.Integer, default=9999)
    total_sales = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # System requirements (stored as JSON string)
    req_os = db.Column(db.String(200), default='Windows 10 64-bit')
    req_processor = db.Column(db.String(200), default='Intel Core i5-8600K')
    req_memory = db.Column(db.String(100), default='8 GB RAM')
    req_graphics = db.Column(db.String(200), default='NVIDIA GeForce GTX 1060')
    req_storage = db.Column(db.String(100), default='50 GB')
    req_os_rec = db.Column(db.String(200), default='Windows 11 64-bit')
    req_processor_rec = db.Column(db.String(200), default='Intel Core i7-10700K')
    req_memory_rec = db.Column(db.String(100), default='16 GB RAM')
    req_graphics_rec = db.Column(db.String(200), default='NVIDIA GeForce RTX 3080')
    req_storage_rec = db.Column(db.String(100), default='100 GB SSD')

    # Relationships
    screenshots = db.relationship('Screenshot', backref='game', lazy=True, cascade='all, delete-orphan')
    features = db.relationship('GameFeature', backref='game', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='game', lazy=True, cascade='all, delete-orphan')
    cart_items = db.relationship('Cart', backref='game', lazy=True, cascade='all, delete-orphan')
    wishlist_items = db.relationship('Wishlist', backref='game', lazy=True, cascade='all, delete-orphan')
    order_items = db.relationship('OrderItem', backref='game', lazy=True)

    def get_discounted_price(self):
        """Return price after discount."""
        if self.discount > 0:
            return round(self.price * (1 - self.discount / 100), 2)
        return self.price

    def get_genre_list(self):
        """Return genres as a list."""
        if self.genre_tags:
            return [tag.strip() for tag in self.genre_tags.split(',')]
        return [self.genre]

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'genre': self.genre,
            'price': self.price,
            'discount': self.discount,
            'discounted_price': self.get_discounted_price(),
            'image': self.image,
            'rating_avg': self.rating_avg,
            'rating_count': self.rating_count,
            'is_featured': self.is_featured,
            'is_free': self.is_free,
            'is_trending': self.is_trending,
            'developer': self.developer
        }

    def __repr__(self):
        return f'<Game {self.title}>'


class Screenshot(db.Model):
    __tablename__ = 'screenshots'

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    image_url = db.Column(db.String(256), nullable=False)
    caption = db.Column(db.String(200), default='')
    sort_order = db.Column(db.Integer, default=0)


class GameFeature(db.Model):
    __tablename__ = 'game_features'

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    feature = db.Column(db.String(200), nullable=False)
    icon = db.Column(db.String(50), default='fa-check')
