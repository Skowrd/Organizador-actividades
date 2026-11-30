#!/bin/sh
cd "$(dirname "$0")"
[ -d venv ] || python3 -m venv venv
. venv/bin/activate
if [ -d wheels ]; then pip install --no-index --find-links=wheels -r requirements.txt; else pip install -r requirements.txt; fi
python manage.py makemigrations gestion_actividades
python manage.py migrate
python manage.py runserver
