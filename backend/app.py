from flask import Flask, jsonify, session, redirect, request, send_from_directory
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_dance.contrib.twitch import make_twitch_blueprint, twitch
from flask_migrate import Migrate
from flask_cors import CORS
from datetime import datetime, timezone, timedelta
from functools import wraps
import json
import redis

from config import Config
from models import db, User, Skin, Pixel, SkinSnapshot, Subscription


def create_app():
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    app.config.from_object(Config)
    
    # Инициализация расширений
    db.init_app(app)
    migrate = Migrate(app, db)
    
    # CORS
    CORS(app, origins=[Config.FRONTEND_URL], supports_credentials=True)
    
    # SocketIO
    socketio = SocketIO(
        app,
        cors_allowed_origins=[Config.FRONTEND_URL],
        async_mode='eventlet',
        message_queue=Config.REDIS_URL
    )
    
    # Twitch OAuth
    twitch_blueprint = make_twitch_blueprint(
        client_id=Config.TWITCH_CLIENT_ID,
        client_secret=Config.TWITCH_CLIENT_SECRET,
        redirect_to='auth.twitch_callback',
        scope=['user:read:email']
    )
    app.register_blueprint(twitch_blueprint, url_prefix='/auth/twitch')
    
    # Redis для кэширования
    redis_client = redis.from_url(Config.REDIS_URL, decode_responses=True)
    
    # ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
    
    def login_required(f):
        """Декоратор для защиты маршрутов"""
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Требуется авторизация'}), 401
            return f(*args, **kwargs)
        return decorated
    
    def get_current_user():
        """Получить текущего пользователя из сессии"""
        if 'user_id' not in session:
            return None
        return User.query.get(session['user_id'])
    
    def get_skin_cache_key(skin_id):
        """Получить ключ кэша для скина"""
        return f'skin:{skin_id}:pixels'
    
    def get_skin_pixels(skin_id):
        """Получить все пиксели скина (из кэша или БД)"""
        # Пробуем получить из кэша
        cached = redis_client.get(get_skin_cache_key(skin_id))
        if cached:
            return json.loads(cached)
        
        # Получаем из БД
        pixels = Pixel.query.filter_by(skin_id=skin_id).order_by(Pixel.created_at).all()
        pixels_data = {}
        for pixel in pixels:
            key = f"{pixel.x},{pixel.y}"
            pixels_data[key] = {
                'color': pixel.color,
                'user_id': pixel.user_id,
                'created_at': pixel.created_at.isoformat()
            }
        
        # Кэшируем на 5 секунд
        redis_client.setex(get_skin_cache_key(skin_id), 5, json.dumps(pixels_data))
        return pixels_data
    
    def update_skin_cache(skin_id, x, y, color, user_id):
        """Обновить кэш скина"""
        key = f"{x},{y}"
        cached = redis_client.get(get_skin_cache_key(skin_id))
        if cached:
            pixels_data = json.loads(cached)
            pixels_data[key] = {
                'color': color,
                'user_id': user_id,
                'created_at': datetime.now(timezone.utc).isoformat()
            }
            redis_client.setex(get_skin_cache_key(skin_id), 5, json.dumps(pixels_data))
    
    def create_skin_snapshot(skin_id):
        """Создать снимок состояния скина"""
        pixels_data = get_skin_pixels(skin_id)
        snapshot = SkinSnapshot(
            skin_id=skin_id,
            timestamp=datetime.now(timezone.utc),
            pixels_data=json.dumps(pixels_data)
        )
        db.session.add(snapshot)
        db.session.commit()
        return snapshot
    
    # ==================== МАРШРУТЫ ====================
    
    @app.route('/')
    def index():
        """Главная страница (для GitHub Pages)"""
        return send_from_directory(app.static_folder, 'index.html')
    
    @app.route('/auth/twitch/callback')
    def twitch_callback():
        """Callback для Twitch OAuth"""
        if not twitch.authorized:
            return redirect('/auth/twitch')
        
        # Получаем данные пользователя из Twitch
        resp = twitch.get('user')
        if resp.status_code != 200:
            return jsonify({'error': 'Ошибка получения данных из Twitch'}), 500
        
        twitch_data = resp.json().get('data', [])[0]
        twitch_id = twitch_data['id']
        
        # Ищем или создаём пользователя
        user = User.query.filter_by(twitch_id=twitch_id).first()
        if not user:
            user = User(
                twitch_id=twitch_id,
                username=twitch_data['login'],
                display_name=twitch_data['display_name'],
                avatar_url=twitch_data.get('profile_image_url')
            )
            db.session.add(user)
            db.session.commit()
        else:
            # Обновляем данные
            user.username = twitch_data['login']
            user.display_name = twitch_data['display_name']
            user.avatar_url = twitch_data.get('profile_image_url')
            db.session.commit()
        
        # Сохраняем в сессии
        session['user_id'] = user.id
        
        return redirect('/')
    
    @app.route('/api/me')
    @login_required
    def get_current_user_info():
        """Получить данные текущего пользователя"""
        user = get_current_user()
        return jsonify(user.to_dict())
    
    @app.route('/api/logout', methods=['POST'])
    @login_required
    def logout():
        """Выйти"""
        session.clear()
        return jsonify({'success': True})
    
    @app.route('/api/skins')
    def get_skins():
        """Получить список скинов"""
        skins = Skin.query.all()
        return jsonify([skin.to_dict() for skin in skins])
    
    @app.route('/api/skins/<int:skin_id>')
    def get_skin(skin_id):
        """Получить данные скина"""
        skin = Skin.query.get_or_404(skin_id)
        return jsonify(skin.to_dict())
    
    @app.route('/api/skins/<int:skin_id>/pixels')
    def get_skin_pixels_endpoint(skin_id):
        """Получить все пиксели скина"""
        pixels_data = get_skin_pixels(skin_id)
        return jsonify(pixels_data)
    
    @app.route('/api/skins/<int:skin_id>/pixels', methods=['POST'])
    @login_required
    def place_pixel(skin_id):
        """Поставить пиксель"""
        user = get_current_user()
        skin = Skin.query.get_or_404(skin_id)
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Нет данных'}), 400
        
        x = data.get('x')
        y = data.get('y')
        color = data.get('color')
        
        if x is None or y is None or color is None:
            return jsonify({'error': 'Недостаточно данных'}), 400
        
        if not (0 <= x < Config.SKIN_WIDTH and 0 <= y < Config.SKIN_HEIGHT):
            return jsonify({'error': 'Некорректные координаты'}), 400
        
        # Проверяем задержку
        last_pixel = Pixel.query.filter_by(
            user_id=user.id,
            skin_id=skin_id
        ).order_by(Pixel.created_at.desc()).first()
        
        last_pixel_time = last_pixel.created_at if last_pixel else None
        if not user.can_place_pixel(last_pixel_time):
            cooldown = user.get_cooldown()
            return jsonify({
                'error': 'Слишком часто',
                'cooldown': cooldown
            }), 429
        
        # Создаём пиксель
        pixel = Pixel(
            skin_id=skin_id,
            user_id=user.id,
            x=x,
            y=y,
            color=color
        )
        db.session.add(pixel)
        db.session.commit()
        
        # Обновляем кэш
        update_skin_cache(skin_id, x, y, color, user.id)
        
        # Отправляем через WebSocket всем подключенным клиентам
        socketio.emit('pixel_placed', {
            'x': x,
            'y': y,
            'color': color,
            'user_id': user.id,
            'username': user.username
        }, room=f'skin_{skin_id}')
        
        return jsonify(pixel.to_dict())
    
    @app.route('/api/skins/<int:skin_id>/snapshot', methods=['POST'])
    @login_required
    def create_snapshot(skin_id):
        """Создать снимок скина"""
        user = get_current_user()
        if not user.is_admin:
            return jsonify({'error': 'Только админы'}), 403
        
        snapshot = create_skin_snapshot(skin_id)
        return jsonify(snapshot.to_dict())
    
    @app.route('/api/skins/<int:skin_id>/snapshots')
    def get_snapshots(skin_id):
        """Получить снимки скина"""
        snapshots = SkinSnapshot.query.filter_by(skin_id=skin_id).order_by(SkinSnapshot.timestamp.desc()).all()
        return jsonify([s.to_dict() for s in snapshots])
    
    @app.route('/api/skins/<int:skin_id>/snapshots/<int:snapshot_id>')
    def get_snapshot(skin_id, snapshot_id):
        """Получить конкретный снимок"""
        snapshot = SkinSnapshot.query.filter_by(
            skin_id=skin_id,
            id=snapshot_id
        ).first_or_404()
        return jsonify({
            'id': snapshot.id,
            'timestamp': snapshot.timestamp.isoformat(),
            'pixels_data': json.loads(snapshot.pixels_data)
        })
    
    @app.route('/api/skins/<int:skin_id>/download')
    def download_skin(skin_id):
        """Скачать скин как PNG"""
        from PIL import Image
        
        skin = Skin.query.get_or_404(skin_id)
        pixels_data = get_skin_pixels(skin_id)
        
        # Создаём изображение
        img = Image.new('RGBA', (Config.SKIN_WIDTH, Config.SKIN_HEIGHT), (0, 0, 0, 0))
        pixels = img.load()
        
        for coord, data in pixels_data.items():
            x, y = map(int, coord.split(','))
            color = data['color']
            # Преобразуем #RRGGBB в RGBA
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            pixels[x, y] = (r, g, b, 255)
        
        # Сохраняем во временный файл
        import io
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        from flask import send_file
        return send_file(
            img_bytes,
            mimetype='image/png',
            as_attachment=True,
            download_name=f'{skin.name}_skin.png'
        )
    
    @app.route('/api/boosty/webhook', methods=['POST'])
    def boosty_webhook():
        """Webhook для Boosty (оплата подписок)"""
        data = request.get_json()
        
        # Здесь должна быть логика обработки webhook от Boosty
        # Примерная структура:
        # - Проверка подписи
        # - Получение данных о подписке
        # - Обновление статуса пользователя
        
        # Псевдокод:
        # user = User.query.filter_by(twitch_id=data['user_external_id']).first()
        # if user:
        #     user.is_subscriber = True
        #     user.subscription_expires_at = datetime.fromisoformat(data['expires_at'])
        #     db.session.commit()
        
        return jsonify({'success': True})
    
    @app.route('/api/boosty/link')
    @login_required
    def link_boosty():
        """Получить ссылку для привязки Boosty"""
        user = get_current_user()
        # Генерируем уникальную ссылку для привязки
        # В реальности нужно создать запись в БД и вернуть ссылку
        link = f"https://boosty.to/{Config.BOOSTY_PROJECT_ID}?user_id={user.twitch_id}"
        return jsonify({'link': link})
    
    # ==================== WebSocket ====================
    
    @socketio.on('connect')
    def handle_connect():
        print(f'Клиент подключился: {request.sid}')
    
    @socketio.on('disconnect')
    def handle_disconnect():
        print(f'Клиент отключился: {request.sid}')
    
    @socketio.on('join_skin')
    def handle_join_skin(data):
        """Подключиться к комнате скина"""
        skin_id = data.get('skin_id')
        if skin_id:
            join_room(f'skin_{skin_id}')
            # Отправляем текущее состояние
            pixels_data = get_skin_pixels(skin_id)
            emit('skin_state', pixels_data)
    
    @socketio.on('leave_skin')
    def handle_leave_skin(data):
        """Отключиться от комнаты скина"""
        skin_id = data.get('skin_id')
        if skin_id:
            leave_room(f'skin_{skin_id}')
    
    # ==================== Инициализация БД ====================
    
    with app.app_context():
        db.create_all()
        
        # Создаём тестовый скин если нет
        if Skin.query.count() == 0:
            test_skin = Skin(name='Default', description='Тестовый скин')
            db.session.add(test_skin)
            db.session.commit()
            print('Создан тестовый скин с ID=1')
    
    return app, socketio


if __name__ == '__main__':
    app, socketio = create_app()
    socketio.run(app, debug=True, port=5000)
