# VisionCaption AI - Deployment Guide (Real-Time Website + Mobile App PWA)

Your project is ready to host as a **real-time web app and installable mobile app (PWA)** with mobile bottom navigation, camera capture, offline shell, live status polling, and Web Share support.

---

## Option 1: Free & Fastest Hosting on Render (Recommended)

Because free cloud plans have ~512 MB RAM, Render deploys with `requirements-lite.txt` and `GEMINI_API_KEY` for **2–4 second real-time analysis** on any phone or browser.

1. Push this project folder to a GitHub repository.
2. Go to https://render.com → **New +** → **Blueprint** (or **Web Service**).
3. Connect your GitHub repo (`render.yaml` is detected automatically).
4. Add environment variable **`GEMINI_API_KEY`** with your Gemini API key from Google AI Studio (https://aistudio.google.com/apikey).
5. Also set **`DJANGO_CSRF_TRUSTED_ORIGINS`** to your Render URL, e.g. `https://visioncaption-ai.onrender.com`.
6. Click **Deploy**.
7. Verify uptime anytime at `https://your-app.onrender.com/health/`.

> **Note:** Render's free filesystem resets on redeploy/sleep. To persist uploaded images & SQLite permanently on Render, attach a persistent disk (e.g. `/var/data`) and set `MEDIA_ROOT=/var/data/media` and `SQLITE_PATH=/var/data/db.sqlite3`.

---

## Option 2: Docker (Any VPS, Railway, Fly.io, Cloud Run)

### Fast Cloud Mode (~120 MB RAM, 2–4s per image)
```bash
docker build -t visioncaption-ai .
docker run -p 8000:8000 \
  -e GEMINI_API_KEY="your-key" \
  -e DJANGO_SECRET_KEY="change-me" \
  -e DJANGO_ALLOWED_HOSTS="*" \
  -e DJANGO_CSRF_TRUSTED_ORIGINS="https://your-domain.com" \
  visioncaption-ai
```

### Full Offline Local AI Mode (needs 4+ GB RAM)
```bash
docker build --build-arg REQ_FILE=requirements.txt -t visioncaption-ai-local .
docker run -p 8000:8000 visioncaption-ai-local
```

---

## Install as a Mobile App (PWA)

Once hosted over **HTTPS** (Render/Railway/Cloud Run provide HTTPS automatically):
- **Android (Chrome/Edge):** Open your site → tap **Install** in the bottom navigation bar (or menu → **Install app**).
- **iPhone / iPad (Safari):** Open your site → tap **Install** in the bottom bar (or **Share → Add to Home Screen**).
- Users get:
  - Standalone full-screen app icon (no browser bar)
  - Thumb-friendly **bottom navigation bar** (Home, Analyze FAB, History, Install)
  - Direct **Take Photo (Camera)** and **Choose Photo (Gallery)** buttons
  - Real-time stage progress bar + live auto-refresh on History
  - Native **Share** button on result pages
  - Offline fallback page & live connection banner

---

## Local Testing Before Hosting
```cmd
cd /d "c:\Users\user\OneDrive\Desktop\drive\Harsha\Harsha\aicaptionimage"
python manage.py runserver
```
Open `http://127.0.0.1:8000/` on desktop or resize Chrome DevTools to mobile width (e.g. `390×844`) to see the mobile bottom navigation bar.
