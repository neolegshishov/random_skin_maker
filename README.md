# 🎨 Skin Battle - Minecraft Skin Pixel Battle

Многопользовательская игра где пользователи совместно рисуют пиксели на Minecraft скине в реальном времени.

## Особенности

- 🔐 **Авторизация через Twitch** - быстрый вход через существующий аккаунт
- 🎯 **Реальное время** - все изменения видны мгновенно через WebSocket
- 🎮 **3D превью** - просмотр скина на 3D модели Minecraft персонажа
- 📜 **История изменений** - полная история всех поставленных пикселей
- 💾 **Экспорт** - возможность скачать скин в любой момент времени
- ⭐ **Система подписок** - платные подписчики получают преимущества:
  - Меньшая задержка между постановкой пикселей (1с вместо 5с)
  - Возможность стирать чужие пиксели (в разработке)
  - Специальный значок подписчика

## Технологический стек

### Backend
- **Flask** - веб-фреймворк
- **Flask-SQLAlchemy** - ORM для работы с БД
- **Flask-SocketIO** - WebSocket для реального времени
- **Flask-Dance** - OAuth2 авторизация (Twitch)
- **Redis** - кэширование и message queue для WebSocket
- **Pillow** - работа с изображениями

### Frontend
- **Vanilla JS** - без тяжелых фреймворков
- **Three.js** - 3D превью скина
- **Socket.IO Client** - WebSocket клиент
- **GitHub Pages** - хостинг фронтенда

## Архитектура

```
┌─────────────────┐         ┌─────────────────┐
│   GitHub Pages  │         │   Flask Server  │
│   (Frontend)    │◄───────►│   (Backend)     │
│                 │  HTTP   │                 │
└─────────────────┘         └────────┬────────┘
         │                          │
         │ WebSocket                │
         │                          ▼
         │                 ┌─────────────────┐
         └────────────────►│   Redis         │
                           │   (Cache/PubSub)│
                           └────────┬────────┘
                                    │
                                    ▼
                           ┌─────────────────┐
                           │   PostgreSQL    │
                           │   (Database)    │
                           └─────────────────┘
```

## Установка

### Требования
- Python 3.10+
- Node.js 18+ (опционально, для разработки)
- Redis (для продакшена)
- PostgreSQL (для продакшена)

### 1. Клонирование репозитория

```bash
git clone https://github.com/your-username/skin-battle.git
cd skin-battle
```

### 2. Настройка Backend

```bash
cd backend

# Создание виртуального окружения
python -m venv venv

# Активация (Windows)
venv\Scripts\activate

# Активация (Linux/Mac)
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Копирование .env
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac

# Редактирование .env - укажите ваши ключи Twitch
```

### 3. Получение ключей Twitch

1. Перейдите на [Twitch Developer Console](https://dev.twitch.tv/console)
2. Создайте новое приложение
3. Получите Client ID и Client Secret
4. Укажите Redirect URI: `http://localhost:5000/auth/twitch/callback`
5. Добавьте ключи в `.env`

### 4. Настройка Frontend

Отредактируйте `frontend/public/app.js`:

```javascript
const API_URL = 'http://localhost:5000';  // URL вашего бэкенда
const SOCKET_URL = 'http://localhost:5000';
```

### 5. Запуск

#### Backend

```bash
cd backend
venv\Scripts\activate  # или source venv/bin/activate
python app.py
```

Сервер запустится на `http://localhost:5000`

#### Frontend (локально)

Просто откройте `frontend/public/index.html` в браузере или используйте Live Server.

#### Frontend (GitHub Pages)

1. Запушьте код в GitHub
2. Включите GitHub Pages в настройках репозитория
3. Frontend будет доступен по адресу `https://your-username.github.io/skin-battle`

## Конфигурация

### Переменные окружения (.env)

| Переменная | Описание | Пример |
|------------|----------|--------|
| `TWITCH_CLIENT_ID` | Client ID из Twitch Console | `abc123...` |
| `TWITCH_CLIENT_SECRET` | Client Secret из Twitch Console | `xyz789...` |
| `TWITCH_REDIRECT_URI` | Redirect URI для OAuth | `http://localhost:5000/auth/twitch/callback` |
| `DATABASE_URL` | URL подключения к БД | `postgresql://user:pass@localhost/skins` |
| `REDIS_URL` | URL подключения к Redis | `redis://localhost:6379/0` |
| `SECRET_KEY` | Секретный ключ для сессий | `your-secret-key` |
| `FRONTEND_URL` | URL фронтенда для CORS | `https://your-username.github.io` |
| `BOOSTY_API_KEY` | API ключ Boosty (опционально) | `boosty_key` |

## API Endpoints

### Авторизация
- `GET /auth/twitch` - Начало авторизации через Twitch
- `GET /auth/twitch/callback` - Callback для OAuth
- `POST /api/logout` - Выход из системы

### Пользователи
- `GET /api/me` - Данные текущего пользователя

### Скины
- `GET /api/skins` - Список всех скинов
- `GET /api/skins/<id>` - Данные конкретного скина
- `GET /api/skins/<id>/pixels` - Все пиксели скина
- `POST /api/skins/<id>/pixels` - Поставить пиксель
- `GET /api/skins/<id>/download` - Скачать скин как PNG

### Снимки (только админы)
- `GET /api/skins/<id>/snapshots` - Список снимков
- `POST /api/skins/<id>/snapshot` - Создать снимок
- `GET /api/skins/<id>/snapshots/<id>` - Конкретный снимок

### Boosty
- `GET /api/boosty/link` - Ссылка для привязки аккаунта
- `POST /api/boosty/webhook` - Webhook для оплаты

## WebSocket события

### Клиент → Сервер
- `join_skin` - Подключиться к комнате скина
- `leave_skin` - Отключиться от комнаты

### Сервер → Клиент
- `skin_state` - Текущее состояние скина
- `pixel_placed` - Новый пиксель установлен

## Оптимизация для 10K пользователей

### Реализованные меры:
1. **Redis кэширование** - данные скина кэшируются на 5 секунд
2. **WebSocket комнаты** - каждый скин в отдельной комнате
3. **Индуксы в БД** - быстрые запросы к пикселям
4. **CDN для статики** - Three.js и Socket.IO через CDN

### Рекомендации для продакшена:
1. Используйте PostgreSQL вместо SQLite
2. Настройте Redis кластер
3. Используйте несколько инстансов Flask за nginx
4. Включите GZip сжатие
5. Настройте rate limiting

## Монетизация

### Boosty интеграция

1. Создайте проект на [Boosty](https://boosty.to)
2. Настройте уровни подписки
3. Получите API ключ
4. Пользователи переходят по ссылке и привязывают аккаунт
5. Webhook автоматически обновляет статус подписки

### Преимущества подписчиков:
- ⚡ Меньшая задержка (1с vs 5с)
- 🎨 Возможность стирать чужие пиксели (в разработке)
- ⭐ Значок подписчика в интерфейсе

## Структура проекта

```
skin-battle/
├── backend/
│   ├── app.py              # Основное приложение
│   ├── config.py           # Конфигурация
│   ├── models.py           # Модели БД
│   ├── requirements.txt    # Python зависимости
│   ├── .env.example        # Пример .env
│   └── migrations/         # Миграции БД
├── frontend/
│   ├── public/
│   │   ├── index.html      # HTML страница
│   │   ├── styles.css      # Стили
│   │   └── app.js          # JavaScript
│   └── .github/
│       └── workflows/
│           └── deploy.yml  # GitHub Actions
└── README.md
```

## Разработка

### Запуск миграций БД

```bash
cd backend
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### Тестирование

```bash
# Backend тесты (в разработке)
pytest

# Frontend тесты (в разработке)
npm test
```

## Лицензия

MIT License

## Контакты

- Telegram: @yourusername
- Email: your@email.com
- Twitch: your_channel

---

**Приятной игры! 🎮**
