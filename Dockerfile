FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Los estáticos se recogen al construir la imagen; la clave solo sirve para este paso.
RUN SECRET_KEY=solo-para-collectstatic python manage.py collectstatic --noinput

# Railway define PORT. Las migraciones y la preparación corren en cada arranque y no repiten lo ya hecho.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py preparar_produccion && gunicorn transformation_centers.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --timeout 60 --access-logfile -"]
