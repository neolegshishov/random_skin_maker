@echo off
REM Запуск сервера

cd backend
call venv\Scripts\activate.bat
python app.py
