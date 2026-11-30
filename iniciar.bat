@echo off
cd /d %~dp0
if not exist venv python -m venv venv
call venv\Scripts\activate
if exist wheels (pip install --no-index --find-links=wheels -r requirements.txt) else (pip install -r requirements.txt)
python manage.py makemigrations gestion_actividades
python manage.py migrate
start http://127.0.0.1:8000
python manage.py runserver
