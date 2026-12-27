"""
Object Detector - Real object detection using YOLOv8 (when available locally)
or cached Hugging Face DETR (facebook/detr-resnet-50).

All bounding boxes are returned consistently as [x1, y1, x2, y2] in the
input image's pixel coordinate space.
"""

import logging
import os
import threading
from pathlib import Path

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def _get_ai_config() -> dict:
    try:
        from django.conf import settings
        return getattr(settings, 'AI_CONFIG', {}) or {}
    except Exception:
        return {}


def _get_base_dir() -> Path:
    try:
        from django.conf import settings
        return Path(settings.BASE_DIR)
    except Exception:
        return Path(__file__).resolve().parents[3]


def _is_hf_cached(model_name: str) -> bool:
    hub_dir = Path.home() / '.cache' / 'huggingface' / 'hub'
    cache_key = 'models--' + model_name.replace('/', '--')
    return (hub_dir / cache_key / 'snapshots').exists()


class ObjectDetector:
    """
    Thread-safe singleton object detector.
    Priority:
      1. Local YOLOv8 weights (fastest and smallest on CPU)
      2. Cached facebook/detr-resnet-50 via Hugging Face Transformers
      3. Empty list (honest reporting — avoids false heuristic detections)
    """

    DEFAULT_YOLO_MODEL = 'yolov8n.pt'
    DEFAULT_DETR_MODEL = 'facebook/detr-resnet-50'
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

    def __init__(self, lazy: bool = True):
        if getattr(self, '_initialized', False):
            return
        cfg = _get_ai_config()
        self.yolo_model_name = cfg.get('object_detector_model', self.DEFAULT_YOLO_MODEL)
        self.detr_model_name = cfg.get('object_detector_hf_model', self.DEFAULT_DETR_MODEL)
        self.auto_download_yolo = bool(cfg.get('auto_download_yolo', False))
        self.default_conf = float(cfg.get('confidence_threshold', 0.45))
        self.detr_conf = float(cfg.get('detr_confidence_threshold', 0.65))
        self.prefer_offline = bool(cfg.get('prefer_offline_models', True))

        self.backend = None  # 'yolo' | 'detr' | None
        self.yolo_model = None
        self.detr_processor = None
        self.detr_model = None
        self.device = 'cpu'
        self._load_attempted = False
        self._initialized = True
        if not lazy:
            self._load_model()

    def _find_local_yolo(self) -> Path | None:
        base = _get_base_dir()
        candidates = [
            Path(self.yolo_model_name),
            base / self.yolo_model_name,
            base / 'models' / self.yolo_model_name,
            Path.home() / '.cache' / 'ultralytics' / self.yolo_model_name,
        ]
        for path in candidates:
            if path.is_file() and path.stat().st_size > 1_000_000:
                return path
        return None

    def _load_model(self) -> bool:
        if self.backend is not None:
            return True

        with self._load_lock:
            if self.backend is not None:
                return True
            if self._load_attempted:
                return False
            self._load_attempted = True

            # 1. Try local YOLO (fastest on CPU, ~6MB weights)
            local_yolo = self._find_local_yolo()
            if local_yolo or self.auto_download_yolo:
                try:
                    from ultralytics import YOLO
                    target = str(local_yolo) if local_yolo else self.yolo_model_name
                    logger.info("Loading YOLO object detector from '%s'", target)
                    self.yolo_model = YOLO(target)
                    self.backend = 'yolo'
                    logger.info("YOLO object detector loaded successfully")
                    return True
                except Exception as exc:
                    logger.warning("YOLO load failed: %s", exc)
                    self.yolo_model = None

            # 2. Try cached DETR model (already present in HF cache)
            detr_cached = _is_hf_cached(self.detr_model_name)
            if detr_cached or not self.prefer_offline:
                try:
                    if detr_cached and self.prefer_offline:
                        os.environ.setdefault('HF_HUB_OFFLINE', '1')
                        os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')

                    import torch
                    from transformers import DetrImageProcessor, DetrForObjectDetection

                    self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
                    logger.info(
                        "Loading DETR object detector '%s' (device=%s, offline=%s)",
                        self.detr_model_name, self.device, detr_cached
                    )
                    self.detr_processor = DetrImageProcessor.from_pretrained(
                        self.detr_model_name,
                        local_files_only=detr_cached,
                    )
                    self.detr_model = DetrForObjectDetection.from_pretrained(
                        self.detr_model_name,
                        local_files_only=detr_cached,
                        low_cpu_mem_usage=True,
                    )
                    self.detr_model.to(self.device)
                    self.detr_model.eval()
                    self.backend = 'detr'
                    logger.info("DETR object detector loaded successfully")
                    return True
                except Exception as exc:
                    logger.warning("DETR load failed: %s", exc)
                    self.detr_processor = None
                    self.detr_model = None

            logger.info("No object detection model available locally")
            return False

    def detect(self, image, confidence_threshold=None, max_detections=25):
        """
        Detect objects in the image.

        Args:
            image: PIL Image or numpy array
            confidence_threshold: Minimum confidence score (0-1)
            max_detections: Cap on returned detections

        Returns:
            List of dicts: {label, confidence, bbox: [x1, y1, x2, y2], quantity: 1}
        """
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        if not isinstance(image, Image.Image):
            raise ValueError("Image must be a PIL Image or numpy array")
        image = image.convert('RGB')
        orig_w, orig_h = image.size

        if not self._load_model():
            return []

        # Downscale for faster CPU inference; map bboxes back to original dimensions
        max_side = max(orig_w, orig_h)
        if max_side > 800:
            scale = 800 / max_side
            work_img = image.resize(
                (max(1, int(orig_w * scale)), max(1, int(orig_h * scale))),
                Image.Resampling.BILINEAR,
            )
            sx = orig_w / work_img.width
            sy = orig_h / work_img.height
        else:
            work_img = image
            sx = sy = 1.0

        detections = []

        # Stricter threshold for flat-shape classes frequently hallucinated on logos/stamps
        ambiguous_classes = {'frisbee', 'surfboard', 'sports ball', 'kite', 'clock', 'donut', 'stop sign'}

        if self.backend == 'yolo' and self.yolo_model is not None:
            conf = float(confidence_threshold if confidence_threshold is not None else self.default_conf)
            try:
                with self._infer_lock:
                    results = self.yolo_model(work_img, conf=conf, verbose=False)
                for result in results:
                    boxes = result.boxes
                    if boxes is None:
                        continue
                    for box in boxes:
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()
                        score = float(box.conf[0])
                        cls_id = int(box.cls[0])
                        label = str(self.yolo_model.names.get(cls_id, f"object_{cls_id}"))
                        # Suppress low-confidence flat circular/shape false positives (e.g. poster stamps)
                        if label.lower() in ambiguous_classes and score < 0.80:
                            continue
                        bx1 = max(0.0, min(float(orig_w), x1 * sx))
                        by1 = max(0.0, min(float(orig_h), y1 * sy))
                        bx2 = max(0.0, min(float(orig_w), x2 * sx))
                        by2 = max(0.0, min(float(orig_h), y2 * sy))
                        if bx2 - bx1 < 2 or by2 - by1 < 2:
                            continue
                        detections.append({
                            'label': label,
                            'confidence': round(score, 4),
                            'bbox': [round(bx1, 1), round(by1, 1), round(bx2, 1), round(by2, 1)],
                            'quantity': 1,
                        })
            except Exception as exc:
                logger.exception("YOLO detection error: %s", exc)

        elif self.backend == 'detr' and self.detr_model is not None:
            conf = float(confidence_threshold if confidence_threshold is not None else self.detr_conf)
            try:
                import torch
                with self._infer_lock:
                    inputs = self.detr_processor(images=work_img, return_tensors='pt')
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    with torch.inference_mode():
                        outputs = self.detr_model(**inputs)
                    target_sizes = torch.tensor([[orig_h, orig_w]], device=self.device)
                    results = self.detr_processor.post_process_object_detection(
                        outputs, threshold=conf, target_sizes=target_sizes
                    )[0]

                id2label = self.detr_model.config.id2label
                for score, label_id, box in zip(
                    results['scores'], results['labels'], results['boxes']
                ):
                    x1, y1, x2, y2 = box.cpu().numpy().tolist()
                    bx1 = max(0.0, min(float(orig_w), x1))
                    by1 = max(0.0, min(float(orig_h), y1))
                    bx2 = max(0.0, min(float(orig_w), x2))
                    by2 = max(0.0, min(float(orig_h), y2))
                    if bx2 - bx1 < 2 or by2 - by1 < 2:
                        continue
                    label = str(id2label.get(int(label_id), f"object_{int(label_id)}"))
                    if label.upper() == 'N/A':
                        continue
                    detections.append({
                        'label': label,
                        'confidence': round(float(score), 4),
                        'bbox': [round(bx1, 1), round(by1, 1), round(bx2, 1), round(by2, 1)],
                        'quantity': 1,
                    })
            except Exception as exc:
                logger.exception("DETR detection error: %s", exc)

        detections.sort(key=lambda d: d['confidence'], reverse=True)
        return detections[:max_detections]
