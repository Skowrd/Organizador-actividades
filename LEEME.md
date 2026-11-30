# Organizador de Actividades Académicas (Django)

## Instalar y ejecutar en el PC del laboratorio
**Windows:** doble clic en `iniciar.bat` (o `python manage.py ...` a mano, ver abajo).
**Linux/Mac:** `sh iniciar.sh`

El script crea un entorno virtual, instala Django, crea la base de datos SQLite y abre
http://127.0.0.1:8000 en el navegador. Para detenerlo: Ctrl+C en la consola.

Pasos manuales equivalentes:
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py makemigrations gestion_actividades
    python manage.py migrate
    python manage.py runserver

## Si el laboratorio no tiene internet
En tu casa, dentro de esta carpeta:  `pip download Django -d wheels`
Lleva la carpeta `wheels` junto al proyecto: `iniciar.bat` la detecta e instala sin internet.
(Descarga las wheels con la misma versión de Python del laboratorio, o con una compatible.)

## Estructura (todo dentro de «Gestionar actividades académicas»)
- `models.py`: Estudiante, Asignatura, Actividad (MER del informe).
- `servicios.py`: ActividadRepositorio (Repository), ActividadServicio (Facade), AutenticacionServicio.
- `views.py` + `templates/`: MVC (en Django, MTV).
- Contraseñas con hash PBKDF2-SHA256 y sal. Recuperación de contraseña: sin servidor de correo, el mensaje
  se imprime en la consola y se muestra en pantalla (solo en modo prototipo).
