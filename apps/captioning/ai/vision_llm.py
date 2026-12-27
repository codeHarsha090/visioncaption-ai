"""
Vision LLM Client (Gemini API) - Optional ultra-fast, high-accuracy backend.

Uses only the Python standard library (zero extra RAM / pip dependencies).
Reads GEMINI_API_KEY from environment variables or a local .env file in BASE_DIR.
Automatically falls back across Gemini Flash models on 404 and records a safe
diagnostic message (never exposing the API key).
"""

import base64
import io
import json
import logging
import os
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)


def _read_dotenv_value(key: str) -> str | None:
    try:
        from django.conf import settings
        env_path = Path(settings.BASE_DIR) / '.env'
    except Exception:
        env_path = Path(__file__).resolve().parents[3] / '.env'

    if not env_path.is_file():
        return None
    try:
        for raw in env_path.read_text(encoding='utf-8').splitlines():
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            if k.strip() == key:
                val = v.strip().strip('"').strip("'")
                return val or None
    except Exception as exc:
        logger.warning("Could not read .env file: %s", exc)
    return None


def get_gemini_api_key() -> str | None:
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if key:
        return key
    return _read_dotenv_value('GEMINI_API_KEY')


def _get_gemini_model() -> str:
    try:
        from django.conf import settings
        cfg = getattr(settings, 'AI_CONFIG', {}) or {}
        return cfg.get('gemini_model', 'gemini-3.5-flash-lite')
    except Exception:
        return os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')


def _image_to_jpeg_base64(image: Image.Image, max_side: int = 1024, quality: int = 85) -> str:
    img = image.convert('RGB')
    if max(img.size) > max_side:
        scale = max_side / max(img.size)
        img = img.resize(
            (max(1, int(img.width * scale)), max(1, int(img.height * scale))),
            Image.Resampling.LANCZOS,
        )
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    return base64.b64encode(buf.getvalue()).decode('ascii')


_ANALYSIS_PROMPT = """Analyze this image carefully and return ONLY a valid JSON object matching this exact schema (no markdown fences, no extra text):
{
  "caption": "One crisp, accurate, natural sentence describing the main subject, text/title if prominent, and setting.",
  "short_caption": "Concise 5-12 word headline.",
  "detailed_caption": "2-4 rich, accurate sentences covering subjects, actions, environment, visible text, and visual details.",
  "deep_description": "Comprehensive 4-6 sentence analytical paragraph covering composition, lighting, colors, mood, subject context, and notable details.",
  "scene_type": "Short category like Movie Poster, Restaurant / Dining Setting, Outdoor Landscape, Street Scene, Portrait, Office / Workspace, Screenshot / UI, Diagram / Infographic, Graphic / Logo, Product Photo, etc.",
  "scene_summary": "One sentence summarizing location/context and notable elements.",
  "ocr_text": "All clearly legible text visible in the image, preserving line breaks. Empty string if no readable text.",
  "primary_theme": "One lowercase word such as nature, urban, indoor, food, people, technology, sports, art, entertainment, fashion, medical, education, business.",
  "secondary_themes": ["up", "to", "three"],
  "mood": "Single adjective or two-word phrase (e.g., Dramatic, Peaceful, Energetic, Warm, Professional).",
  "visual_style": "Short phrase (e.g., Cinematic Poster, Candid Photography, Editorial, Digital Illustration, Minimalist, Screenshot).",
  "activities": [
    {"activity_name": "Short label", "confidence": 0.9, "rationale": "Brief visual evidence."}
  ],
  "objects": [
    {"label": "person", "confidence": 0.94, "box_2d": [100, 200, 900, 800]}
  ],
  "time_of_day": "Daytime | Morning | Evening / Dusk | Night | Studio / Indoors | Not Applicable",
  "lighting_type": "Natural / Outdoor | Dramatic / Low-Key | Bright / High-Key | Ambient / Indoor | Digital / Synthetic",
  "confidence": 0.93
}
For "objects", list up to 10 clearly visible main objects with bounding boxes "box_2d" as [ymin, xmin, ymax, xmax] integers scaled from 0 to 1000."""


def _extract_error_message(body_bytes: bytes) -> str:
    try:
        parsed = json.loads(body_bytes.decode('utf-8', errors='replace'))
        err = parsed.get('error')
        if isinstance(err, dict) and err.get('message'):
            return str(err['message'])[:180]
    except Exception:
        pass
    return body_bytes.decode('utf-8', errors='replace')[:180].strip()


class GeminiVisionAnalyzer:
    """Fast cloud vision analyzer powered by the Gemini generateContent REST API."""

    API_URL_TEMPLATE = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    MODELS_LIST_URL = 'https://generativelanguage.googleapis.com/v1beta/models?pageSize=100'
    FALLBACK_MODELS = (
        'gemini-3.5-flash-lite',
        'gemini-3.5-flash',
        'gemini-3.0-flash',
        'gemini-2.5-flash',
        'gemini-2.5-flash-lite',
    )
    _discovered_models: list[str] | None = None

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: int = 30):
        self.api_key = api_key if api_key is not None else get_gemini_api_key()
        self.model = model or _get_gemini_model()
        self.timeout = timeout
        self.last_error: str | None = None
        self.last_model_used: str | None = None

    def is_available(self) -> bool:
        return bool(self.api_key)

    def _discover_flash_models(self) -> list[str]:
        """Auto-discover active Flash models supporting generateContent for this API key."""
        if not self.api_key:
            return []
        try:
            req = urllib.request.Request(
                self.MODELS_LIST_URL,
                headers={'x-goog-api-key': self.api_key},
                method='GET',
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
            found = []
            for item in payload.get('models', []):
                name = str(item.get('name', '')).removeprefix('models/')
                methods = item.get('supportedGenerationMethods') or []
                if 'generateContent' not in methods:
                    continue
                lower = name.lower()
                if 'flash' in lower and 'tts' not in lower and 'embedding' not in lower and 'image' not in lower and 'audio' not in lower:
                    found.append(name)
            # Prefer newest/lite flash models first
            found.sort(key=lambda m: (
                0 if 'flash-lite' in m or 'flash' in m else 1,
                -int(''.join(c for c in m.split('.')[0] if c.isdigit()) or '0'),
                m,
            ))
            GeminiVisionAnalyzer._discovered_models = found[:6]
            return GeminiVisionAnalyzer._discovered_models
        except Exception as exc:
            logger.warning("Gemini model discovery skipped: %s", exc)
            return []

    def _model_candidates(self) -> list[str]:
        ordered = [self.model]
        for candidate in self.FALLBACK_MODELS:
            if candidate not in ordered:
                ordered.append(candidate)
        if GeminiVisionAnalyzer._discovered_models:
            for candidate in GeminiVisionAnalyzer._discovered_models:
                if candidate not in ordered:
                    ordered.append(candidate)
        return ordered

    def analyze(self, image: Image.Image) -> dict | None:
        """
        Analyze a PIL image with Gemini Vision and return parsed dict,
        or None if unavailable/failed so caller falls back cleanly.
        """
        self.last_error = None
        self.last_model_used = None

        if not self.api_key:
            self.last_error = 'GEMINI_API_KEY is not configured in environment variables.'
            return None

        try:
            b64_image = _image_to_jpeg_base64(image)
        except Exception as exc:
            self.last_error = f'Image encoding failed: {exc}'
            return None

        payload = {
            'contents': [{
                'parts': [
                    {'text': _ANALYSIS_PROMPT},
                    {
                        'inline_data': {
                            'mime_type': 'image/jpeg',
                            'data': b64_image,
                        }
                    },
                ]
            }],
            'generationConfig': {
                'temperature': 0.2,
                'responseMimeType': 'application/json',
                'maxOutputTokens': 1200,
            },
        }
        body_bytes = json.dumps(payload).encode('utf-8')

        candidates = self._model_candidates()
        tried: set[str] = set()
        did_discover = False

        idx = 0
        while idx < len(candidates):
            model_name = candidates[idx]
            idx += 1
            if model_name in tried:
                continue
            tried.add(model_name)

            url = self.API_URL_TEMPLATE.format(model=model_name)
            req = urllib.request.Request(
                url,
                data=body_bytes,
                headers={
                    'Content-Type': 'application/json',
                    'x-goog-api-key': self.api_key,
                },
                method='POST',
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = json.loads(resp.read().decode('utf-8'))

                res_candidates = raw.get('candidates') or []
                if not res_candidates:
                    self.last_error = f'Gemini ({model_name}) returned no candidates.'
                    logger.warning(self.last_error)
                    continue

                parts = res_candidates[0].get('content', {}).get('parts') or []
                text = ''.join(p.get('text', '') for p in parts).strip()
                if not text:
                    self.last_error = f'Gemini ({model_name}) returned empty output.'
                    logger.warning(self.last_error)
                    continue

                if text.startswith('```'):
                    text = text.strip('`')
                    if text.lower().startswith('json'):
                        text = text[4:]
                    text = text.strip()

                data = json.loads(text)
                if not isinstance(data, dict) or not data.get('caption'):
                    self.last_error = f'Gemini ({model_name}) returned unexpected JSON format.'
                    logger.warning(self.last_error)
                    continue

                self.last_model_used = model_name
                self.last_error = None
                return data
            except urllib.error.HTTPError as exc:
                detail = _extract_error_message(exc.read() if hasattr(exc, 'read') else b'')
                self.last_error = f'Gemini HTTP {exc.code} ({model_name}): {detail}'
                logger.warning(self.last_error)
                if exc.code in (404, 429, 503):
                    # If preferred models all 404, auto-discover active models from Google's API once
                    if exc.code == 404 and not did_discover and idx >= len(candidates):
                        did_discover = True
                        for m in self._discover_flash_models():
                            if m not in tried:
                                candidates.append(m)
                    continue
                return None
            except Exception as exc:
                self.last_error = f'Gemini error ({model_name}): {exc}'
                logger.warning(self.last_error)
                return None

        return None
