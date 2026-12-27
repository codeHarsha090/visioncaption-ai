"""
Caption Model - BLIP based image captioning.

Uses a thread-safe singleton with offline-first loading and low-memory CPU
settings so repeated analyses stay fast without network timeouts or OOM risk.
"""

import logging
import os
import re
import threading
from pathlib import Path

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def _configure_offline_env(model_name: str) -> bool:
    """Enable HF offline mode when the requested model is already cached."""
    hub_dir = Path.home() / '.cache' / 'huggingface' / 'hub'
    cache_key = 'models--' + model_name.replace('/', '--')
    if (hub_dir / cache_key / 'snapshots').exists():
        os.environ.setdefault('HF_HUB_OFFLINE', '1')
        os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
        os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
        return True
    return False


def _get_ai_config() -> dict:
    try:
        from django.conf import settings
        return getattr(settings, 'AI_CONFIG', {}) or {}
    except Exception:
        return {}


def clean_caption_text(text: str) -> str:
    """Normalize tokenizer artifacts, spacing, punctuation, and casing."""
    if not text:
        return ''
    text = text.strip()
    # Fix BLIP/BERT WordPiece apostrophe spacing: "player ' s" -> "player's"
    text = re.sub(r"\s*'\s*(s|t|re|ve|ll|d|m)\b", r"'\1", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+'", "'", text)
    text = re.sub(r"'\s+", "'", text)
    # Fix common BLIP typo tokens on screenshots
    text = re.sub(r'\bscreenshoter\b', 'screenshot', text, flags=re.IGNORECASE)
    text = re.sub(r'\bscreen\s+shot\b', 'screenshot', text, flags=re.IGNORECASE)
    # Remove spaces before punctuation
    text = re.sub(r'\s+([.,!?;:])', r'\1', text)
    # Collapse repeated spaces and quotes
    text = re.sub(r'\s+', ' ', text).strip(' "\'')
    if not text:
        return ''
    # Remove consecutive duplicate words while keeping trailing punctuation
    words = text.split()
    deduped = [words[0]]
    for word in words[1:]:
        prev_bare = deduped[-1].lower().strip('.,!?;:')
        curr_bare = word.lower().strip('.,!?;:')
        if curr_bare and curr_bare == prev_bare:
            if not deduped[-1].endswith(('.', '!', '?')) and word.endswith(('.', '!', '?')):
                deduped[-1] += word[-1]
        else:
            deduped.append(word)
    text = ' '.join(deduped)
    # Capitalize first character
    return text[0].upper() + text[1:] if len(text) > 1 else text.upper()


class CaptionGenerator:
    """
    Image caption generator using Salesforce BLIP.
    Thread-safe singleton that loads once and reuses the model in memory.
    """

    DEFAULT_MODEL_NAME = 'Salesforce/blip-image-captioning-base'
    _instance = None
    _init_lock = threading.Lock()
    _load_lock = threading.Lock()
    _infer_lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._init_lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instance = instance
        return cls._instance

    def __init__(self, lazy: bool = False):
        if getattr(self, '_initialized', False):
            return
        cfg = _get_ai_config()
        self.model_name = cfg.get('caption_model_name', self.DEFAULT_MODEL_NAME)
        self.prefer_offline = cfg.get('prefer_offline_models', True)
        self.default_max_new_tokens = int(cfg.get('max_caption_length', 48))
        self.default_num_beams = int(cfg.get('num_beams', 1))
        self.enable_second_prompt = bool(cfg.get('enable_second_prompt_if_short', True))
        self.device = 'cpu'
        self.processor = None
        self.model = None
        self.model_loaded = False
        self.last_used_fallback = False
        self.load_error = None
        self._initialized = True
        if not lazy:
            self.ensure_loaded()

    def ensure_loaded(self) -> bool:
        """Load BLIP model once in a thread-safe way."""
        if self.model_loaded and self.model is not None and self.processor is not None:
            return True

        with self._load_lock:
            if self.model_loaded and self.model is not None and self.processor is not None:
                return True

            try:
                is_cached = _configure_offline_env(self.model_name) if self.prefer_offline else False

                import torch
                from transformers import BlipProcessor, BlipForConditionalGeneration

                self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
                if self.device == 'cpu':
                    cpu_count = os.cpu_count() or 2
                    torch.set_num_threads(max(1, min(4, cpu_count)))

                logger.info(
                    "Loading BLIP caption model '%s' (device=%s, offline=%s)",
                    self.model_name, self.device, is_cached
                )

                local_only = is_cached
                try:
                    processor = BlipProcessor.from_pretrained(
                        self.model_name,
                        local_files_only=local_only,
                    )
                    model = BlipForConditionalGeneration.from_pretrained(
                        self.model_name,
                        local_files_only=local_only,
                        low_cpu_mem_usage=True,
                    )
                except OSError:
                    if not local_only:
                        raise
                    logger.warning("Local BLIP cache incomplete; retrying online load")
                    os.environ.pop('HF_HUB_OFFLINE', None)
                    os.environ.pop('TRANSFORMERS_OFFLINE', None)
                    processor = BlipProcessor.from_pretrained(self.model_name)
                    model = BlipForConditionalGeneration.from_pretrained(
                        self.model_name,
                        low_cpu_mem_usage=True,
                    )

                model.to(self.device)
                model.eval()
                self.processor = processor
                self.model = model
                self.model_loaded = True
                self.load_error = None
                logger.info("BLIP caption model loaded successfully")
                return True
            except Exception as exc:
                self.load_error = str(exc)
                logger.exception("Failed to load BLIP model '%s': %s", self.model_name, exc)
                self.model = None
                self.processor = None
                self.model_loaded = False
                return False

    def _run_blip(self, image: Image.Image, prompt: str = None, max_new_tokens: int = 40, num_beams: int = 1) -> str:
        import torch

        if prompt:
            inputs = self.processor(image, text=prompt, return_tensors='pt')
        else:
            inputs = self.processor(image, return_tensors='pt')
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        gen_kwargs = {
            'max_new_tokens': max(12, min(max_new_tokens, 80)),
            'num_beams': max(1, min(num_beams, 4)),
            'repetition_penalty': 1.15,
            'no_repeat_ngram_size': 3,
        }
        with torch.inference_mode():
            output = self.model.generate(**inputs, **gen_kwargs)

        raw_caption = self.processor.decode(output[0], skip_special_tokens=True)
        return clean_caption_text(raw_caption)

    def generate(self, image, max_length=None, num_beams=None):
        """
        Generate an accurate, cleaned caption for the input image.

        Returns:
            Generated caption string
        """
        caption, _ = self.generate_with_confidence(
            image, max_length=max_length, num_beams=num_beams
        )
        return caption

    _SPAM_PHRASES = (
        'movie review', 'film review', 'wallpaper', 'stock photo',
        'youtube thumbnail', 'click here', 'download free',
    )

    def _is_weak_caption(self, caption: str) -> bool:
        if not caption:
            return True
        lower = caption.lower()
        if any(phrase in lower for phrase in self._SPAM_PHRASES):
            return True
        return len(caption.split()) < 4

    def generate_with_confidence(self, image, max_length=None, num_beams=None, ocr_hint: str = ''):
        """
        Generate a caption and return (caption, confidence_score).
        Runs one fast BLIP pass (~13s warm on CPU); only runs a targeted
        second prompt when the first pass is too short or contains a common
        web-caption hallucination (e.g. "movie review").
        """
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        if not isinstance(image, Image.Image):
            raise ValueError("Image must be a PIL Image or numpy array")
        image = image.convert('RGB')

        # Pre-resize huge images before feeding the processor (BLIP uses 384x384 internally)
        max_side = max(image.size)
        if max_side > 1024:
            scale = 1024 / max_side
            image = image.resize(
                (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
                Image.Resampling.BILINEAR,
            )

        max_new_tokens = int(max_length or self.default_max_new_tokens)
        beams = int(num_beams or self.default_num_beams)

        if self.ensure_loaded():
            try:
                with self._infer_lock:
                    caption = self._run_blip(image, prompt=None, max_new_tokens=max_new_tokens, num_beams=beams)

                    if self.enable_second_prompt and self._is_weak_caption(caption):
                        # Pick a context-aware prompt to steer away from web-caption clichés
                        lower = caption.lower()
                        if any(k in lower for k in ('movie', 'film', 'poster', 'review')):
                            prompt = 'a photograph of'
                        elif ocr_hint and len(ocr_hint) > 15:
                            prompt = 'a picture showing'
                        else:
                            prompt = 'a photograph of'

                        alt = self._run_blip(
                            image,
                            prompt=prompt,
                            max_new_tokens=max_new_tokens,
                            num_beams=beams,
                        )
                        if alt and not self._is_weak_caption(alt):
                            # Strip overly generic lead-in if the rest is descriptive
                            cleaned_alt = re.sub(r'^A photograph of\s+', 'A scene featuring ', alt, flags=re.IGNORECASE)
                            caption = clean_caption_text(cleaned_alt)
                        elif alt and len(alt.split()) > len(caption.split()):
                            caption = clean_caption_text(alt)

                if caption:
                    self.last_used_fallback = False
                    word_count = len(caption.split())
                    if self._is_weak_caption(caption):
                        confidence = 0.60
                    elif word_count >= 7:
                        confidence = 0.86
                    elif word_count >= 4:
                        confidence = 0.78
                    else:
                        confidence = 0.68
                    return caption, confidence
            except Exception as exc:
                logger.exception("Error generating caption with BLIP: %s", exc)

        self.last_used_fallback = True
        return self._generate_fallback_caption(image), 0.35

    def _generate_fallback_caption(self, image: Image.Image) -> str:
        """Generate a descriptive fallback caption when BLIP is unavailable."""
        width, height = image.size
        if width > height * 1.2:
            orientation = 'landscape'
        elif height > width * 1.2:
            orientation = 'portrait'
        else:
            orientation = 'square'

        brightness = 'well-lit'
        tone_desc = 'balanced'
        try:
            arr = np.array(image.resize((64, 64)))
            mean_val = float(arr.mean())
            if mean_val > 185:
                brightness = 'bright'
            elif mean_val > 110:
                brightness = 'well-lit'
            elif mean_val > 55:
                brightness = 'dimly lit'
            else:
                brightness = 'dark'

            r_m, g_m, b_m = float(arr[:, :, 0].mean()), float(arr[:, :, 1].mean()), float(arr[:, :, 2].mean())
            if r_m > g_m + 18 and r_m > b_m + 18:
                tone_desc = 'warm-toned'
            elif b_m > r_m + 18 and b_m > g_m + 10:
                tone_desc = 'cool-toned'
            elif g_m > r_m + 12 and g_m > b_m + 12:
                tone_desc = 'green-toned'
        except Exception:
            pass

        return f"A {brightness}, {tone_desc} {orientation} image (caption model unavailable)"
