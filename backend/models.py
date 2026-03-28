from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


class User(db.Model):
    """Пользователь"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    twitch_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    username = db.Column(db.String(100), nullable=False)
    display_name = db.Column(db.String(100))
    avatar_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Подписка
    is_subscriber = db.Column(db.Boolean, default=False)
    subscription_expires_at = db.Column(db.DateTime, nullable=True)
    
    # Админ
    is_admin = db.Column(db.Boolean, default=False)
    
    # Связи
    pixels = db.relationship('Pixel', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_cooldown(self):
        """Получить задержку между постановкой пикселей"""
        from config import Config
        if self.is_admin:
            return Config.PIXEL_COOLDOWN_ADMIN
        if self.is_subscriber and self.subscription_expires_at and self.subscription_expires_at > datetime.now(timezone.utc):
            return Config.PIXEL_COOLDOWN_SUBSCRIBER
        return Config.PIXEL_COOLDOWN_DEFAULT
    
    def can_place_pixel(self, last_pixel_time):
        """Проверить, может ли пользователь поставить пиксель"""
        if last_pixel_time is None:
            return True
        cooldown = self.get_cooldown()
        now = datetime.now(timezone.utc)
        return (now - last_pixel_time.replace(tzinfo=timezone.utc)).total_seconds() >= cooldown
    
    def to_dict(self):
        return {
            'id': self.id,
            'twitch_id': self.twitch_id,
            'username': self.username,
            'display_name': self.display_name,
            'avatar_url': self.avatar_url,
            'is_subscriber': self.is_subscriber,
            'is_admin': self.is_admin
        }


class Skin(db.Model):
    """Скин (поле для пикселей)"""
    __tablename__ = 'skins'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Связи
    pixels = db.relationship('Pixel', backref='skin', lazy='dynamic', cascade='all, delete-orphan', order_by='Pixel.created_at')
    snapshots = db.relationship('SkinSnapshot', backref='skin', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class Pixel(db.Model):
    """Пиксель на скине"""
    __tablename__ = 'pixels'
    
    id = db.Column(db.Integer, primary_key=True)
    skin_id = db.Column(db.Integer, db.ForeignKey('skins.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    x = db.Column(db.Integer, nullable=False)
    y = db.Column(db.Integer, nullable=False)
    color = db.Column(db.String(7), nullable=False)  # #RRGGBB
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    
    # Индекс для быстрого получения последнего пикселя пользователя
    __table_args__ = (
        db.Index('idx_pixel_user_skin', 'user_id', 'skin_id', 'created_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'skin_id': self.skin_id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'x': self.x,
            'y': self.y,
            'color': self.color,
            'created_at': self.created_at.isoformat()
        }


class SkinSnapshot(db.Model):
    """Снимок состояния скина в момент времени"""
    __tablename__ = 'skin_snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    skin_id = db.Column(db.Integer, db.ForeignKey('skins.id'), nullable=False, index=True)
    timestamp = db.Column(db.DateTime, nullable=False, index=True)
    pixels_data = db.Column(db.Text, nullable=False)  # JSON с данными пикселей
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def to_dict(self):
        return {
            'id': self.id,
            'skin_id': self.skin_id,
            'timestamp': self.timestamp.isoformat(),
            'pixels_data': self.pixels_data,
            'created_at': self.created_at.isoformat()
        }


class Subscription(db.Model):
    """Подписка пользователя"""
    __tablename__ = 'subscriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    boosty_subscription_id = db.Column(db.String(100), unique=True)
    tier = db.Column(db.String(50))  # Уровень подписки
    started_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    user = db.relationship('User', backref=db.backref('subscriptions', lazy='dynamic'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'tier': self.tier,
            'started_at': self.started_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'is_active': self.is_active
        }
