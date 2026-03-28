@echo off
REM Скрипт для запуска проекта

echo ========================================
echo Skin Battle - Запуск проекта
echo ========================================
echo.

REM Проверка виртуального окружения
if not exist "backend\venv" (
    echo Создание виртуального окружения...
    cd backend
    python -m venv venv
    cd ..
)

REM Активация виртуального окружения
echo Активация виртуального окружения...
call backend\venv\Scripts\activate.bat

REM Установка зависимостей
echo Установка зависимостей...
pip install -r backend\requirements.txt

REM Создание .env если нет
if not exist "backend\.env" (
    echo.
    echo ========================================
    echo ВНИМАНИЕ: Создайте файл backend\.env
    echo Скопируйте backend\.env.example в backend\.env
    echo И заполните ключи Twitch API
    echo ========================================
    echo.
)

REM Инициализация БД
echo Инициализация базы данных...
cd backend
python -c "from app import create_app; app, _ = create_app()"
cd ..

echo.
echo ========================================
echo Проект готов к запуску!
echo.
echo Для запуска сервера выполните:
echo   cd backend
echo   venv\Scripts\activate
echo   python app.py
echo.
echo Затем откройте в браузере:
echo   frontend\public\index.html
echo ========================================
