"""
Inference Service - Central coordinator for the AI analysis pipeline.

Supports two seamless modes:
  1. Fast Cloud + Local Hybrid (when GEMINI_API_KEY is set in env or .env):
     Uses Gemini Vision API (~2-4s, ultra-accurate captions + OCR + scene/theme)
     combined with fast local YOLOv8n bounding boxes (when yolov8n.pt is present)
     and OpenCV color/clarity/blueprint analytics.
  2. Fully Local Offline Fallback:
     Uses cached BLIP + YOLOv8n (or cached DETR) + Tesseract OCR (or cached EasyOCR)
     + OpenCV color/clarity/blueprint analytics.
"""

import logging
import threading
import time

import cv2
import numpy as np
from django.conf import settings
from django.db import transaction
from PIL import Image, ImageOps

from ..models import (
    UploadImage, AnalysisResult, DetectedObject, SpatialRelation,
    ActivityTag, ReferenceLink, ColorPaletteEntry, LayoutZone
)
from ..ai.caption_model import CaptionGenerator, clean_caption_text
from ..ai.object_detector import ObjectDetector
from ..ai.ocr_reader import OCRReader
from ..ai.scene_understanding import SceneUnderstanding
from ..ai.vision_llm import GeminiVisionAnalyzer
from .citation_service import CitationService
from .post_processor import PostProcessor
from .advanced_analysis_service import AdvancedAnalysisService

logger = logging.getLogger(__name__)

# Thread-safe in-memory progress store
_PROGRESS_LOCK = threading.Lock()
_PROGRESS_STATE = {}
_ACTIVE_UPLOADS = set()


def set_progress(upload_id, stage: str, message: str, percent: int):
    key = str(upload_id)
    with _PROGRESS_LOCK:
        _PROGRESS_STATE[key] = {
            'stage': stage,
            'message': message,
            'percent': max(0, min(100, int(percent))),
            'updated_at': time.time(),
        }


def get_progress(upload_id) -> dict | None:
    key = str(upload_id)
    with _PROGRESS_LOCK:
        info = _PROGRESS_STATE.get(key)
        return dict(info) if info else None


def mark_active(upload_id):
    with _PROGRESS_LOCK:
        _ACTIVE_UPLOADS.add(str(upload_id))


def unmark_active(upload_id):
    with _PROGRESS_LOCK:
        _ACTIVE_UPLOADS.discard(str(upload_id))


def is_active(upload_id) -> bool:
    with _PROGRESS_LOCK:
        return str(upload_id) in _ACTIVE_UPLOADS


class InferenceService:
    """
    Central service that coordinates all AI models and produces
    the final structured analysis result.
    """

    def __init__(self):
        self.caption_generator = CaptionGenerator(lazy=True)
        self.object_detector = ObjectDetector(lazy=True)
        self.ocr_reader = OCRReader()
        self.scene_understanding = SceneUnderstanding()
        self.citation_service = CitationService()
        self.post_processor = PostProcessor()
        self.advanced_analysis = AdvancedAnalysisService()
        self.gemini_analyzer = GeminiVisionAnalyzer()

    def run_analysis(self, upload_id):
        """
        Run the complete AI analysis pipeline for an uploaded image.
        Supports re-analyzing an existing upload safely.
        """
        start_time = time.time()
        key = str(upload_id)
        mark_active(key)

        upload = UploadImage.objects.get(id=upload_id)
        upload.status = 'processing'
        upload.error_message = ''
        upload.save(update_fields=['status', 'error_message'])

        try:
            set_progress(key, 'loading', 'Loading and normalizing image...', 8)
            with Image.open(upload.image.path) as source_image:
                source_format = (source_image.format or '').upper() or None
                oriented = ImageOps.exif_transpose(source_image)
                image = oriented.convert('RGB')

            if upload.width != image.width or upload.height != image.height:
                upload.width = image.width
                upload.height = image.height
                upload.save(update_fields=['width', 'height'])

            image_array = np.array(image)
            ai_cfg = getattr(settings, 'AI_CONFIG', {}) or {}
            use_gemini = bool(ai_cfg.get('use_gemini_if_configured', True))

            # Optional fast cloud pass via Gemini Vision API (~2-4s)
            gemini_result = None
            gemini_warning = None
            if use_gemini:
                if self.gemini_analyzer.is_available():
                    set_progress(key, 'caption', 'Analyzing image with Gemini Vision AI...', 30)
                    gemini_result = self.gemini_analyzer.analyze(image)
                    if not gemini_result and self.gemini_analyzer.last_error:
                        gemini_warning = self.gemini_analyzer.last_error
                else:
                    gemini_warning = 'GEMINI_API_KEY is not set in Environment Variables.'

            engine_parts = []
            ocr_available = False
            ocr_text = ''
            ocr_conf = 0.0

            if gemini_result:
                # High-accuracy cloud caption + OCR + theme + scene
                used_model = self.gemini_analyzer.last_model_used or self.gemini_analyzer.model
                caption = clean_caption_text(gemini_result.get('caption', ''))
                caption_conf = float(gemini_result.get('confidence', 0.92))
                caption_conf = max(0.5, min(0.98, caption_conf))
                ocr_text = (gemini_result.get('ocr_text') or '').strip()
                ocr_conf = 0.92 if ocr_text else 0.0
                ocr_available = True
                engine_parts.append(f"Gemini Vision ({used_model})")

                # Run fast local YOLOv8n only for bounding boxes (skip slow DETR in cloud mode)
                set_progress(key, 'objects', 'Detecting object bounding boxes...', 60)
                detections = []
                if self.object_detector._find_local_yolo() is not None:
                    try:
                        detections = self.object_detector.detect(image)
                        engine_parts.append('YOLOv8n')
                    except Exception as exc:
                        logger.warning("Local YOLO detection error: %s", exc)
                        detections = []

                # If local YOLO isn't available (e.g., Render free tier), use Gemini's detected objects + boxes
                if not detections and isinstance(gemini_result.get('objects'), list):
                    img_w, img_h = image.size
                    for item in gemini_result['objects'][:15]:
                        if not isinstance(item, dict) or not item.get('label'):
                            continue
                        label = str(item['label']).strip().lower()[:100]
                        try:
                            conf = max(0.3, min(0.99, float(item.get('confidence', 0.85))))
                        except (ValueError, TypeError):
                            conf = 0.85
                        box = item.get('box_2d')
                        if isinstance(box, list) and len(box) == 4:
                            try:
                                ymin, xmin, ymax, xmax = [float(v) for v in box]
                                x1 = max(0.0, min(float(img_w), xmin / 1000.0 * img_w))
                                y1 = max(0.0, min(float(img_h), ymin / 1000.0 * img_h))
                                x2 = max(0.0, min(float(img_w), xmax / 1000.0 * img_w))
                                y2 = max(0.0, min(float(img_h), ymax / 1000.0 * img_h))
                                if x2 - x1 < 4 or y2 - y1 < 4:
                                    x1, y1, x2, y2 = 0.0, 0.0, float(img_w), float(img_h)
                            except (ValueError, TypeError):
                                x1, y1, x2, y2 = 0.0, 0.0, float(img_w), float(img_h)
                        else:
                            x1, y1, x2, y2 = 0.0, 0.0, float(img_w), float(img_h)
                        detections.append({
                            'label': label,
                            'confidence': round(conf, 4),
                            'bbox': [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)],
                            'quantity': 1,
                        })
            else:
                # Fully local offline pipeline: fast YOLO + OCR first, then BLIP with OCR hint
                set_progress(key, 'objects', 'Detecting objects and bounding boxes (YOLOv8n)...', 22)
                try:
                    detections = self.object_detector.detect(image)
                    if self.object_detector.backend == 'yolo':
                        engine_parts.append('YOLOv8n')
                    elif self.object_detector.backend == 'detr':
                        engine_parts.append('DETR-ResNet50')
                except Exception as exc:
                    logger.warning("Object detection error for %s: %s", key, exc)
                    detections = []

                set_progress(key, 'ocr', 'Scanning image for visible text (OCR)...', 40)
                try:
                    ocr_available = self.ocr_reader.is_available()
                    if ocr_available:
                        ocr_text, ocr_conf = self.ocr_reader.extract_text_with_confidence(image)
                        engine_parts.append(self.ocr_reader.engine.title() + ' OCR')
                except Exception as exc:
                    logger.warning("OCR skipped for %s: %s", key, exc)
                    ocr_text, ocr_conf = '', 0.0

                set_progress(key, 'caption', 'Generating AI image caption (local BLIP)...', 58)
                caption, caption_conf = self.caption_generator.generate_with_confidence(
                    image, ocr_hint=ocr_text
                )
                engine_parts.insert(
                    0, 'BLIP-base' if not self.caption_generator.last_used_fallback else 'Visual Fallback'
                )

            detection_conf = (
                round(sum(d['confidence'] for d in detections) / len(detections), 4)
                if detections else 0.0
            )

            # Scene understanding (spatial relations + activities)
            set_progress(key, 'scene', 'Analyzing scene context, activities, and spatial relations...', 78)
            scene_info = self.scene_understanding.analyze(
                image=image,
                caption=caption,
                objects=detections,
                ocr_text=ocr_text,
            )

            # Clarity metrics (OpenCV)
            clarity_data = self._assess_clarity_extended(image_array, detections, ocr_text)

            # Post-process results
            processed = self.post_processor.process_caption(
                caption=caption,
                detections=detections,
                ocr_text=ocr_text,
                scene_info=scene_info,
                clarity_data=clarity_data,
                ocr_available=ocr_available,
            )
            final_caption = processed.get('caption') or caption

            # Advanced analysis (color palette, harmony, themes, layout, complexity, metadata)
            set_progress(key, 'analysis', 'Computing color palette, composition, and deep insights...', 88)
            advanced_results = self.advanced_analysis.analyze(
                image=image,
                detections=detections,
                ocr_text=ocr_text,
                caption=final_caption,
                scene_info=scene_info,
            )

            color_analysis = advanced_results.get('color_analysis', {})
            theme_analysis = advanced_results.get('theme_analysis', {})
            dimensional_analysis = advanced_results.get('dimensional_analysis', {})
            structural_analysis = advanced_results.get('structural_analysis', {})
            metadata_analysis = advanced_results.get('metadata_analysis', {})
            complexity_analysis = advanced_results.get('complexity_analysis', {})
            supplementary_analysis = advanced_results.get('supplementary_analysis', {})
            deep_description = advanced_results.get('deep_description', '')

            short_caption = processed.get('short_caption', final_caption)
            detailed_caption = processed.get('detailed_caption', final_caption)
            scene_summary = processed.get('summary', scene_info.get('scene_summary', ''))
            scene_type = processed.get('scene_type', 'General Scene')
            activities = list(scene_info.get('activities', []))

            # Merge richer Gemini Vision fields cleanly when available
            if gemini_result:
                if gemini_result.get('short_caption'):
                    short_caption = str(gemini_result['short_caption']).strip()
                if gemini_result.get('detailed_caption'):
                    detailed_caption = str(gemini_result['detailed_caption']).strip()
                if gemini_result.get('deep_description'):
                    deep_description = str(gemini_result['deep_description']).strip()
                if gemini_result.get('scene_type'):
                    scene_type = str(gemini_result['scene_type']).strip()
                if gemini_result.get('scene_summary'):
                    scene_summary = str(gemini_result['scene_summary']).strip()
                if gemini_result.get('primary_theme'):
                    theme_analysis['primary_theme'] = str(gemini_result['primary_theme']).strip().lower()
                if isinstance(gemini_result.get('secondary_themes'), list):
                    theme_analysis['secondary_themes'] = [
                        str(t).strip().lower() for t in gemini_result['secondary_themes'][:3] if str(t).strip()
                    ]
                if gemini_result.get('mood'):
                    theme_analysis['mood'] = {
                        'mood': str(gemini_result['mood']).strip(),
                        'description': 'Inferred from visual composition, lighting, and subject matter.',
                    }
                if gemini_result.get('visual_style'):
                    style_val = str(gemini_result['visual_style']).strip()
                    theme_analysis['style'] = {
                        'primary_style': style_val,
                        'style_tags': [style_val],
                    }
                if gemini_result.get('time_of_day'):
                    supplementary_analysis.setdefault('temporal_indicators', {})['time_of_day'] = str(
                        gemini_result['time_of_day']
                    ).strip()
                if gemini_result.get('lighting_type'):
                    supplementary_analysis.setdefault('environmental_factors', {})['lighting_type'] = str(
                        gemini_result['lighting_type']
                    ).strip()
                g_acts = gemini_result.get('activities')
                if isinstance(g_acts, list) and g_acts:
                    activities = []
                    for act in g_acts[:5]:
                        if isinstance(act, dict) and act.get('activity_name'):
                            try:
                                act_conf = float(act.get('confidence', 0.85))
                            except (ValueError, TypeError):
                                act_conf = 0.85
                            activities.append({
                                'activity_name': str(act['activity_name']).strip(),
                                'confidence': max(0.1, min(0.99, act_conf)),
                                'rationale': str(act.get('rationale', 'Visual scene inference')).strip(),
                            })

            if source_format and 'file_info' in metadata_analysis:
                metadata_analysis['file_info']['format'] = source_format
            metadata_analysis['analysis_engine'] = ' + '.join(engine_parts) if engine_parts else 'Local Pipeline'

            # Overall confidence score
            confidence_score = self._calculate_confidence(
                caption_conf=caption_conf,
                detections=detections,
                detection_conf=detection_conf,
                scene_info=scene_info,
                clarity_data=clarity_data,
            )

            warnings_list = list(processed.get('warnings', []))
            if gemini_warning and not gemini_result:
                warnings_list.insert(0, {
                    'type': 'gemini_status',
                    'message': f'Cloud AI note: {gemini_warning}',
                })

            set_progress(key, 'saving', 'Saving analysis report...', 95)

            with transaction.atomic():
                AnalysisResult.objects.filter(upload=upload).delete()

                analysis = AnalysisResult.objects.create(
                    upload=upload,
                    caption=final_caption,
                    short_caption=short_caption[:255],
                    detailed_caption=detailed_caption,
                    scene_summary=scene_summary,
                    scene_type=scene_type[:100],
                    clarity_score=round(clarity_data['clarity_score'], 4),
                    clarity_label=clarity_data['clarity_label'],
                    resolution=clarity_data['resolution'],
                    blur_estimate=clarity_data['blur_estimate'],
                    brightness_level=clarity_data['brightness_level'],
                    contrast_quality=clarity_data['contrast_quality'],
                    reliability_note=clarity_data['reliability_note'],
                    confidence_score=round(confidence_score, 4),
                    caption_confidence=round(caption_conf, 4),
                    detection_confidence=round(detection_conf, 4),
                    ocr_confidence=round(ocr_conf, 4),
                    ocr_text=ocr_text,
                    object_count=len(detections),
                    warnings=warnings_list,
                    processing_time=round(time.time() - start_time, 2),
                    deep_description=deep_description,
                    theme_analysis=theme_analysis,
                    dimensional_analysis=dimensional_analysis,
                    structural_analysis=structural_analysis,
                    metadata_analysis=metadata_analysis,
                    complexity_analysis=complexity_analysis,
                    supplementary_analysis=supplementary_analysis,
                    color_analysis=color_analysis,
                    color_harmony=color_analysis.get('harmony', {}).get('type', ''),
                    color_temperature=color_analysis.get('temperature', {}).get('temperature', ''),
                    primary_theme=theme_analysis.get('primary_theme', '')[:50],
                    mood=(theme_analysis.get('mood', {}).get('mood', '') if theme_analysis.get('mood') else '')[:50],
                    visual_style=theme_analysis.get('style', {}).get('primary_style', '')[:50],
                    complexity_score=round(complexity_analysis.get('complexity_percentage', 50) / 100.0, 4),
                    estimated_time=complexity_analysis.get('estimated_processing_time', ''),
                    orientation=dimensional_analysis.get('orientation', ''),
                    aspect_ratio=dimensional_analysis.get('aspect_category', ''),
                    resolution_category=dimensional_analysis.get('resolution_category', ''),
                    megapixels=dimensional_analysis.get('megapixels', 0),
                    vibrancy_score=color_analysis.get('vibrancy_score', {}).get('score', 0),
                    print_size_300dpi=dimensional_analysis.get('print_size_inches', {}).get('at_300dpi', ''),
                    depth_type=structural_analysis.get('depth_analysis', {}).get('depth_type', ''),
                    composition_type=structural_analysis.get('composition_type', ''),
                    visual_balance=structural_analysis.get('visual_balance', {}).get('type', ''),
                    thirds_alignment_score=structural_analysis.get('rule_of_thirds', {}).get('alignment_score', 0),
                )

                DetectedObject.objects.bulk_create([
                    DetectedObject(
                        analysis=analysis,
                        label=det['label'],
                        confidence=det['confidence'],
                        bbox_x=det.get('bbox', [0, 0, 0, 0])[0],
                        bbox_y=det.get('bbox', [0, 0, 0, 0])[1],
                        bbox_w=det.get('bbox', [0, 0, 0, 0])[2],
                        bbox_h=det.get('bbox', [0, 0, 0, 0])[3],
                        quantity=det.get('quantity', 1),
                    )
                    for det in detections
                ])

                SpatialRelation.objects.bulk_create([
                    SpatialRelation(
                        analysis=analysis,
                        subject=rel['subject'],
                        relation=rel['relation'],
                        object_name=rel['object'],
                        confidence=rel['confidence'],
                    )
                    for rel in scene_info.get('spatial_relations', [])
                ])

                ActivityTag.objects.bulk_create([
                    ActivityTag(
                        analysis=analysis,
                        activity_name=act['activity_name'][:100],
                        confidence=act['confidence'],
                        rationale=act['rationale'],
                    )
                    for act in activities
                ])

                references = self.citation_service.get_references()
                ReferenceLink.objects.bulk_create([
                    ReferenceLink(
                        analysis=analysis,
                        title=ref['title'],
                        url=ref['url'],
                        source_type=ref['source_type'],
                        citation_note=ref.get('citation_note', ''),
                    )
                    for ref in references
                ])

                color_palette = color_analysis.get('palette', []) or self._extract_color_palette(image_array)
                ColorPaletteEntry.objects.bulk_create([
                    ColorPaletteEntry(
                        analysis=analysis,
                        hex_code=color['hex'],
                        rgb_red=color['rgb']['r'],
                        rgb_green=color['rgb']['g'],
                        rgb_blue=color['rgb']['b'],
                        color_name=color['name'],
                        percentage=color['percentage'],
                        hsl_hue=color.get('hsl', {}).get('h', 0),
                        hsl_saturation=color.get('hsl', {}).get('s', 0),
                        hsl_lightness=color.get('hsl', {}).get('l', 0),
                    )
                    for color in color_palette
                ])

                layout_zones = self._analyze_layout_zones(image_array, detections, structural_analysis)
                LayoutZone.objects.bulk_create([
                    LayoutZone(
                        analysis=analysis,
                        zone_type=zone['zone_type'],
                        zone_label=zone['zone_label'],
                        description=zone['description'],
                        dominant_objects=zone['dominant_objects'],
                        confidence=zone['confidence'],
                        edge_density=zone.get('edge_density', 0),
                    )
                    for zone in layout_zones
                ])

                upload.status = 'completed'
                upload.error_message = ''
                upload.save(update_fields=['status', 'error_message'])

            set_progress(key, 'completed', 'Analysis complete!', 100)
            return analysis

        except Exception as exc:
            logger.exception("Analysis failed for upload %s", key)
            upload.status = 'failed'
            upload.error_message = str(exc)
            upload.save(update_fields=['status', 'error_message'])
            set_progress(key, 'failed', str(exc), 0)
            raise
        finally:
            unmark_active(key)

    def _assess_clarity_extended(self, image_array, detections, ocr_text):
        height, width = image_array.shape[:2]
        total_pixels = width * height
        resolution = f"{width}x{height}"

        scale = min(1.0, 1024 / max(height, width))
        sample = (
            cv2.resize(image_array, (max(1, int(width * scale)), max(1, int(height * scale))), interpolation=cv2.INTER_AREA)
            if scale < 1.0 else image_array
        )
        gray = cv2.cvtColor(sample, cv2.COLOR_RGB2GRAY) if len(sample.shape) == 3 else sample

        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if laplacian_var > 400:
            blur_estimate = 'Low'
        elif laplacian_var > 90:
            blur_estimate = 'Medium'
        else:
            blur_estimate = 'High'

        mean_brightness = float(np.mean(gray))
        if mean_brightness > 165:
            brightness_level = 'High'
        elif mean_brightness > 85:
            brightness_level = 'Good'
        elif mean_brightness > 45:
            brightness_level = 'Low'
        else:
            brightness_level = 'Very Low'

        std_dev = float(np.std(gray))
        if std_dev > 65:
            contrast_quality = 'High'
        elif std_dev > 35:
            contrast_quality = 'Medium'
        else:
            contrast_quality = 'Low'

        clarity_score = 0.45
        if total_pixels >= 1920 * 1080:
            clarity_score += 0.2
        elif total_pixels >= 1280 * 720:
            clarity_score += 0.15
        elif total_pixels >= 640 * 480:
            clarity_score += 0.1

        if blur_estimate == 'Low':
            clarity_score += 0.2
        elif blur_estimate == 'Medium':
            clarity_score += 0.1
        else:
            clarity_score -= 0.12

        if brightness_level in ('High', 'Good'):
            clarity_score += 0.1
        elif brightness_level == 'Very Low':
            clarity_score -= 0.15

        if contrast_quality == 'High':
            clarity_score += 0.1
        elif contrast_quality == 'Low':
            clarity_score -= 0.08

        clarity_score = max(0.15, min(0.98, clarity_score))

        if clarity_score >= 0.72:
            clarity_label = 'high'
            reliability_note = 'High reliability — image quality is well-suited for detailed analysis.'
        elif clarity_score >= 0.45:
            clarity_label = 'medium'
            reliability_note = 'Medium reliability — some fine details may be less certain.'
        else:
            clarity_label = 'low'
            reliability_note = 'Low reliability — lighting, blur, or resolution may affect accuracy.'

        return {
            'clarity_score': round(clarity_score, 4),
            'clarity_label': clarity_label,
            'resolution': resolution,
            'blur_estimate': blur_estimate,
            'brightness_level': brightness_level,
            'contrast_quality': contrast_quality,
            'reliability_note': reliability_note,
        }

    def _calculate_confidence(self, caption_conf, detections, detection_conf, scene_info, clarity_data):
        clarity_score = clarity_data.get('clarity_score', 0.5)
        if detections:
            confidence = (
                clarity_score * 0.25
                + caption_conf * 0.35
                + detection_conf * 0.30
                + (0.10 if scene_info.get('scene_summary') else 0.05)
            )
        else:
            confidence = (
                clarity_score * 0.35
                + caption_conf * 0.50
                + (0.15 if scene_info.get('scene_summary') else 0.05)
            )
        return max(0.1, min(0.98, confidence))

    def _extract_color_palette(self, image_array):
        if len(image_array.shape) == 2:
            image_array = np.stack([image_array] * 3, axis=-1)
        elif image_array.shape[2] == 4:
            image_array = image_array[:, :, :3]

        h, w = image_array.shape[:2]
        scale = min(1.0, 256 / max(h, w))
        if scale < 1.0:
            image_array = cv2.resize(
                image_array,
                (max(1, int(w * scale)), max(1, int(h * scale))),
                interpolation=cv2.INTER_AREA,
            )

        pixels = image_array.reshape(-1, 3)
        try:
            from sklearn.cluster import MiniBatchKMeans
            kmeans = MiniBatchKMeans(n_clusters=8, random_state=42, n_init=3, batch_size=1024)
            kmeans.fit(pixels)
            centers = kmeans.cluster_centers_
            labels = kmeans.labels_
            total_pixels = len(pixels)
            colors = []
            for i, center in enumerate(centers):
                r, g, b = int(center[0]), int(center[1]), int(center[2])
                pct = (float(np.sum(labels == i)) / total_pixels) * 100.0
                colors.append({
                    'hex': f"#{r:02x}{g:02x}{b:02x}",
                    'rgb': {'r': r, 'g': g, 'b': b},
                    'name': self._get_color_name(r, g, b),
                    'percentage': round(pct, 2),
                    'hsl': self._rgb_to_hsl(r, g, b),
                })
            colors.sort(key=lambda x: x['percentage'], reverse=True)
            return colors
        except Exception:
            return self._extract_colors_simple(image_array)

    def _rgb_to_hsl(self, r, g, b):
        r, g, b = r / 255.0, g / 255.0, b / 255.0
        max_c, min_c = max(r, g, b), min(r, g, b)
        l = (max_c + min_c) / 2.0
        if max_c == min_c:
            h = s = 0.0
        else:
            d = max_c - min_c
            s = d / (2.0 - max_c - min_c) if l > 0.5 else d / (max_c + min_c)
            if max_c == r:
                h = ((g - b) / d + (6.0 if g < b else 0.0)) / 6.0
            elif max_c == g:
                h = ((b - r) / d + 2.0) / 6.0
            else:
                h = ((r - g) / d + 4.0) / 6.0
        return {'h': round(h * 360, 1), 's': round(s * 100, 1), 'l': round(l * 100, 1)}

    def _extract_colors_simple(self, image_array):
        h, w = image_array.shape[:2]
        regions = [
            image_array[:h // 4, :w // 4],
            image_array[:h // 4, w * 3 // 4:],
            image_array[h * 3 // 4:, :w // 4],
            image_array[h * 3 // 4:, w * 3 // 4:],
            image_array[h // 4:h * 3 // 4, w // 4:w * 3 // 4],
        ]
        colors = []
        for region in regions:
            if region.size == 0:
                continue
            avg = np.mean(region.reshape(-1, 3), axis=0)
            r, g, b = int(avg[0]), int(avg[1]), int(avg[2])
            colors.append({
                'hex': f"#{r:02x}{g:02x}{b:02x}",
                'rgb': {'r': r, 'g': g, 'b': b},
                'name': self._get_color_name(r, g, b),
                'percentage': 20.0,
                'hsl': self._rgb_to_hsl(r, g, b),
            })
        return colors

    def _get_color_name(self, r, g, b):
        colors = {
            'Black': ([0, 0, 0], [45, 45, 45]),
            'Dark Gray': ([45, 45, 45], [95, 95, 95]),
            'Gray': ([95, 95, 95], [150, 150, 150]),
            'Light Gray': ([150, 150, 150], [205, 205, 205]),
            'White': ([205, 205, 205], [255, 255, 255]),
            'Red': ([185, 0, 0], [255, 95, 95]),
            'Dark Red': ([95, 0, 0], [185, 50, 50]),
            'Orange': ([210, 95, 0], [255, 180, 80]),
            'Yellow': ([200, 195, 0], [255, 255, 100]),
            'Green': ([0, 145, 0], [105, 255, 105]),
            'Dark Green': ([0, 65, 0], [105, 145, 85]),
            'Cyan': ([0, 190, 190], [105, 255, 255]),
            'Blue': ([0, 40, 175], [105, 130, 255]),
            'Dark Blue': ([0, 0, 95], [85, 85, 175]),
            'Purple': ([130, 0, 185], [200, 100, 255]),
            'Pink': ([200, 100, 150], [255, 185, 225]),
            'Brown': ([95, 50, 10], [180, 120, 80]),
            'Beige': ([200, 180, 140], [255, 235, 190]),
        }
        for name, (lower, upper) in colors.items():
            if lower[0] <= r <= upper[0] and lower[1] <= g <= upper[1] and lower[2] <= b <= upper[2]:
                return name
        brightness = (r + g + b) / 3.0
        if brightness < 50:
            return 'Very Dark'
        if brightness > 210:
            return 'Near White'
        if r > g and r > b:
            return 'Warm Reddish'
        if g > r and g > b:
            return 'Greenish'
        if b > r and b > g:
            return 'Cool Bluish'
        return 'Neutral Gray'

    def _analyze_layout_zones(self, image_array, detections, structural_analysis=None):
        if len(image_array.shape) == 2:
            image_array = np.stack([image_array] * 3, axis=-1)
        elif image_array.shape[2] == 4:
            image_array = image_array[:, :, :3]

        h, w = image_array.shape[:2]
        h_thirds, w_thirds = h // 3, w // 3
        zone_densities = (structural_analysis or {}).get('zone_densities', {})

        def avg_density(keys):
            vals = [zone_densities.get(k, 0.0) for k in keys]
            return round(sum(vals) / len(vals), 2) if vals else 0.0

        objects_by_zone = self._categorize_objects_by_zone(detections, h, w)

        zone_definitions = [
            ('background', 'Background (Top)', self._get_zone_colors(image_array[:h_thirds].reshape(-1, 3)),
             objects_by_zone['background'], avg_density(['top_left', 'top_center', 'top_right'])),
            ('midground', 'Midground (Middle)', self._get_zone_colors(image_array[h_thirds:2 * h_thirds].reshape(-1, 3)),
             objects_by_zone['midground'], avg_density(['mid_left', 'mid_center', 'mid_right'])),
            ('foreground', 'Foreground (Bottom)', self._get_zone_colors(image_array[2 * h_thirds:].reshape(-1, 3)),
             objects_by_zone['foreground'], avg_density(['bottom_left', 'bottom_center', 'bottom_right'])),
            ('left_zone', 'Left Frame', self._get_zone_colors(image_array[:, :w_thirds].reshape(-1, 3)),
             objects_by_zone['left'], avg_density(['top_left', 'mid_left', 'bottom_left'])),
            ('center_zone', 'Central Focus', self._get_zone_colors(image_array[:, w_thirds:2 * w_thirds].reshape(-1, 3)),
             objects_by_zone['center'], avg_density(['top_center', 'mid_center', 'bottom_center'])),
            ('right_zone', 'Right Frame', self._get_zone_colors(image_array[:, 2 * w_thirds:].reshape(-1, 3)),
             objects_by_zone['right'], avg_density(['top_right', 'mid_right', 'bottom_right'])),
            ('top_zone', 'Upper Half', self._get_zone_colors(image_array[:h // 2].reshape(-1, 3)),
             objects_by_zone['top'], avg_density(['top_left', 'top_center', 'top_right'])),
            ('bottom_zone', 'Lower Half', self._get_zone_colors(image_array[h // 2:].reshape(-1, 3)),
             objects_by_zone['bottom'], avg_density(['bottom_left', 'bottom_center', 'bottom_right'])),
        ]

        zones = []
        for zone_type, zone_label, colors, objects, edge_density in zone_definitions:
            dominant_colors = ', '.join(colors[:2]) if colors else 'Neutral'
            dominant_objects = list(dict.fromkeys(obj['label'] for obj in objects))[:4]
            if dominant_objects:
                description = f"{len(objects)} object(s) present ({', '.join(dominant_objects)}). Dominant tone: {dominant_colors}."
            else:
                description = f"No discrete objects centered here. Dominant tone: {dominant_colors}."

            zones.append({
                'zone_type': zone_type,
                'zone_label': zone_label,
                'description': description,
                'dominant_objects': dominant_objects,
                'confidence': round(min(0.95, 0.72 + len(objects) * 0.05) if objects else 0.55, 2),
                'edge_density': edge_density,
            })
        return zones

    def _get_zone_colors(self, pixels):
        if len(pixels) == 0:
            return []
        avg = np.mean(pixels, axis=0)
        return [self._get_color_name(int(avg[0]), int(avg[1]), int(avg[2]))]

    def _categorize_objects_by_zone(self, detections, height, width):
        zones = {
            'background': [], 'midground': [], 'foreground': [],
            'left': [], 'center': [], 'right': [],
            'top': [], 'bottom': [],
        }
        for det in detections:
            bbox = det.get('bbox', [0, 0, 0, 0])
            if len(bbox) != 4:
                continue
            x1, y1, x2, y2 = bbox
            center_x = (x1 + x2) / 2.0
            center_y = (y1 + y2) / 2.0
            rel_y = center_y / max(1, height)
            rel_x = center_x / max(1, width)

            if rel_y < 0.33:
                zones['background'].append(det)
            elif rel_y < 0.67:
                zones['midground'].append(det)
            else:
                zones['foreground'].append(det)

            if rel_x < 0.33:
                zones['left'].append(det)
            elif rel_x < 0.67:
                zones['center'].append(det)
            else:
                zones['right'].append(det)

            if rel_y < 0.5:
                zones['top'].append(det)
            else:
                zones['bottom'].append(det)

        return zones
