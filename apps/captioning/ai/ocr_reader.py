"""
OCR Reader - Polarity-aware multi-pass text extraction using Tesseract
(when installed) or locally cached EasyOCR models.

Handles dark movie posters, dark-mode UI screenshots, and bright documents
with strict confidence and noise-token filtering.
"""

import logging
import re
import shutil
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def _find_tesseract_cmd() -> str | None:
    cmd = shutil.which('tesseract')
    if cmd:
        return cmd
    candidates = [
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        str(Path.home() / 'AppData' / 'Local' / 'Programs' / 'Tesseract-OCR' / 'tesseract.exe'),
    ]
    for path in candidates:
        if Path(path).is_file():
            return path
    return None


def _has_complete_easyocr_models() -> bool:
    model_dir = Path.home() / '.EasyOCR' / 'model'
    if not model_dir.is_dir():
        return False
    return (model_dir / 'craft_mlt_25k.pth').is_file() and (model_dir / 'english_g2.pth').is_file()


def _is_noise_token(tok: str) -> bool:
    """Reject common OCR artifacts from decorative fonts, textures, or dark noise."""
    if not tok:
        return True
    alnum = re.sub(r'[^A-Za-z0-9]', '', tok)
    if not alnum:
        return True
    # Mostly punctuation/symbols
    if len(alnum) / max(1, len(tok)) < 0.7:
        return True
    # Single character (allow only A, I, or digits)
    if len(alnum) == 1 and alnum.upper() not in ('A', 'I') and not alnum.isdigit():
        return True
    # Repeated identical character artifact like "SSS", "III", "ooo"
    if len(alnum) >= 2 and len(set(alnum.lower())) == 1:
        return True
    # Weird consonant-only 2-char artifacts like "vv", "wv"
    if len(alnum) == 2 and alnum.isalpha() and alnum.lower() in ('wv', 'vw', 'ww', 'ii', 'll', 'wo', 'ee', 'er'):
        return True
    return False


def _normalize_ocr_line(words: list[str], dark_bg: bool) -> str | None:
    """Clean one OCR line and drop pure garbage fragments."""
    cleaned = []
    for raw in words:
        tok = raw.strip(" |\\/`~_^*")
        if _is_noise_token(tok):
            continue
        cleaned.append(tok)

    if not cleaned:
        return None

    real_words = [re.sub(r'[^A-Za-z0-9]', '', w) for w in cleaned]
    real_words = [w for w in real_words if len(w) >= 2]
    if not real_words:
        return None

    # On dark/stylized posters drop isolated tiny 2-letter fragments
    if dark_bg and len(cleaned) == 1 and len(real_words[0]) <= 3 and not real_words[0].isdigit():
        return None

    # Drop short lines made exclusively of tiny 2-3 char non-word noise (e.g. "ver wv")
    if len(cleaned) <= 2 and all(len(w) <= 3 and not w.isdigit() for w in real_words):
        if len(cleaned) == 2 and not any(w.lower() in ('ok', 'no', 'on', 'go', 'to', 'in', 'of', 'by', 'at', 'or', 'is', 'us', 'me', 'we', 'up', 'ai', 'id', 'pm', 'am') for w in real_words):
            return None

    line = re.sub(r'\s+', ' ', ' '.join(cleaned)).strip()

    # If line is predominantly uppercase (e.g. "BATTALION wHo FIGHTS ALONE"), normalize casing
    letters = [c for c in line if c.isalpha()]
    if len(letters) >= 6:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
        if upper_ratio >= 0.72:
            line = line.upper()

    return line if len(line) >= 2 else None


def _clean_ocr_text(text: str) -> str:
    if not text:
        return ''
    lines = []
    for raw_line in text.splitlines():
        line = re.sub(r'\s+', ' ', raw_line).strip()
        if len(line) >= 2 and re.search(r'[A-Za-z0-9]', line):
            lines.append(line)
    return '\n'.join(lines).strip()


class OCRReader:
    """
    Thread-safe singleton OCR reader.
    Uses polarity-aware multi-pass Tesseract if installed, otherwise locally cached EasyOCR.
    """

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

    def __init__(self):
        if getattr(self, '_initialized', False):
            return
        self.engine = 'none'
        self.reader = None
        self.tesseract_cmd = None
        self._load_attempted = False
        self._initialized = True

    def _load_model(self) -> bool:
        if self.engine != 'none':
            return True

        with self._load_lock:
            if self.engine != 'none':
                return True
            if self._load_attempted:
                return False
            self._load_attempted = True

            tess_cmd = _find_tesseract_cmd()
            if tess_cmd:
                try:
                    import pytesseract
                    pytesseract.pytesseract.tesseract_cmd = tess_cmd
                    self.tesseract_cmd = tess_cmd
                    self.engine = 'tesseract'
                    logger.info("OCR configured with Tesseract: %s", tess_cmd)
                    return True
                except Exception as exc:
                    logger.warning("Tesseract import failed: %s", exc)

            if _has_complete_easyocr_models():
                try:
                    import easyocr
                    logger.info("Loading cached EasyOCR reader")
                    self.reader = easyocr.Reader(['en'], gpu=False, download_enabled=False, verbose=False)
                    self.engine = 'easyocr'
                    logger.info("EasyOCR reader loaded successfully")
                    return True
                except Exception as exc:
                    logger.warning("EasyOCR load failed: %s", exc)
                    self.reader = None

            logger.info("No local OCR engine available (Tesseract missing, EasyOCR models incomplete)")
            return False

    def is_available(self) -> bool:
        return self._load_model()

    def extract_text(self, image) -> str:
        text, _ = self.extract_text_with_confidence(image)
        return text

    def extract_text_with_confidence(self, image) -> tuple[str, float]:
        if isinstance(image, np.ndarray):
            pil_image = Image.fromarray(image)
        elif isinstance(image, Image.Image):
            pil_image = image
        else:
            raise ValueError("Image must be a PIL Image or numpy array")

        if not self._load_model():
            return '', 0.0

        pil_image = pil_image.convert('RGB')
        rgb = np.array(pil_image)
        h, w = rgb.shape[:2]
        max_side = max(h, w)
        if max_side > 1400:
            scale = 1400 / max_side
            rgb = cv2.resize(rgb, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)

        if self.engine == 'tesseract':
            return self._extract_with_tesseract(rgb)

        if self.engine == 'easyocr' and self.reader is not None:
            return self._extract_with_easyocr(rgb)

        return '', 0.0

    def _extract_with_tesseract(self, rgb: np.ndarray) -> tuple[str, float]:
        import pytesseract

        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        mean_lum = float(np.mean(gray))
        dark_bg = mean_lum < 115

        if dark_bg:
            inv = 255 - gray
            _, inv_otsu = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            passes = [
                (inv, '--psm 11'),
                (inv_otsu, '--psm 11'),
            ]
        else:
            clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8)).apply(gray)
            passes = [
                (gray, '--psm 3'),
                (clahe, '--psm 11'),
            ]

        best_lines: list[str] = []
        best_score = 0.0
        best_conf = 0.0

        with self._infer_lock:
            for mat, cfg in passes:
                try:
                    data = pytesseract.image_to_data(
                        mat, output_type=pytesseract.Output.DICT, config=cfg
                    )
                except Exception as exc:
                    logger.warning("Tesseract pass (%s) error: %s", cfg, exc)
                    continue

                lines_map: dict[tuple, list[str]] = {}
                confs: list[float] = []
                for i, raw in enumerate(data.get('text', [])):
                    tok = (raw or '').strip()
                    try:
                        conf = float(data['conf'][i])
                    except (ValueError, TypeError):
                        conf = -1.0
                    if not tok or conf < 72:
                        continue
                    cleaned_tok = tok.strip(" |\\/`~_^*")
                    if _is_noise_token(cleaned_tok):
                        continue
                    key = (data['block_num'][i], data['par_num'][i], data['line_num'][i])
                    lines_map.setdefault(key, []).append(cleaned_tok)
                    confs.append(conf / 100.0)

                lines: list[str] = []
                for words in lines_map.values():
                    line = _normalize_ocr_line(words, dark_bg=dark_bg)
                    if line:
                        lines.append(line)

                if not lines:
                    continue

                avg_c = sum(confs) / len(confs) if confs else 0.0
                total_chars = sum(len(l) for l in lines)
                score = avg_c * (total_chars ** 0.5)
                if score > best_score:
                    best_score = score
                    best_lines = lines
                    best_conf = avg_c

        if not best_lines:
            return '', 0.0
        return '\n'.join(best_lines), round(best_conf, 3)

    def _extract_with_easyocr(self, rgb: np.ndarray) -> tuple[str, float]:
        try:
            with self._infer_lock:
                results = self.reader.readtext(rgb)
            texts = []
            confs = []
            for (_, text, conf) in results:
                txt = (text or '').strip()
                if conf >= 0.45 and not _is_noise_token(txt):
                    texts.append(txt)
                    confs.append(float(conf))
            cleaned = _clean_ocr_text('\n'.join(texts))
            if cleaned and confs:
                return cleaned, round(sum(confs) / len(confs), 3)
        except Exception as exc:
            logger.warning("EasyOCR error: %s", exc)
        return '', 0.0

    def preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        rgb = np.array(image.convert('RGB'))
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        if float(np.mean(gray)) < 115:
            gray = 255 - gray
        return Image.fromarray(gray)
