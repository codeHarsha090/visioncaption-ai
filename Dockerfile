# VisionCaption AI - Production Dockerfile
# Default uses lightweight cloud requirements (Gemini Vision API + OpenCV + ReportLab).
# For full local offline PyTorch/BLIP/YOLO mode inside Docker, build with:
#   docker build --build-arg REQ_FILE=requirements.txt -t visioncaption-ai .

FROM python:3.11-slim

ARG REQ_FILE=requirements-lite.txt
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=False \
    SERVE_MEDIA=True

WORKDIR /app

# Install minimal system libs (plus Tesseract OCR for local fallback)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-lite.txt ./
RUN pip install --no-cache-dir -r ${REQ_FILE}

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 180"]
