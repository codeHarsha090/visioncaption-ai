# VisionCaption AI

Real-time AI image captioning, object detection, OCR, scene understanding, and visual analytics — built with Django and installable as a **Mobile App (PWA)** with bottom navigation, camera capture, offline shell, and Web Share support.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/codeHarsha090/visioncaption-ai)

## Features
- **Fast Hybrid AI Pipeline**:
  - **Cloud Mode (2–4s, recommended for hosting):** Set `GEMINI_API_KEY` for high-accuracy captions, OCR (including stylized posters/screenshots), scene classification, themes, mood, and activities.
  - **Offline Local Mode:** Automatically falls back to **BLIP-base** + **YOLOv8n** (or cached DETR) + polarity-aware **Tesseract OCR**.
- **Rich Visual Analytics:** Dominant color palette & psychology, color harmony/temperature/vibrancy, depth & composition analysis, rule of thirds, 8-zone blueprint layout, complexity score, technical metadata & histogram, and clarity metrics.
- **Interactive UI & Mobile App (PWA):**
  - Sticky mobile bottom navigation bar (**Home**, floating **Analyze** camera button, **History**, **Install**)
  - Direct **Take Photo** (camera) & **Choose Photo** (gallery) controls
  - Interactive bounding-box overlay with Show/Hide toggle
  - Real-time stage progress bar + live History auto-polling
  - One-click **Copy**, native **Share**, **Retry / Re-analyze**, **AJAX Feedback**, and downloadable **JSON / PDF** reports
  - Root-scoped Service Worker (`/sw.js`), Web App Manifest, offline page (`/offline/`), and `/health/` endpoint

## Run Locally
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Deploy to Cloud
See [DEPLOYMENT.md](DEPLOYMENT.md) for **Render** (free tier with `render.yaml`) and **Docker** instructions.
