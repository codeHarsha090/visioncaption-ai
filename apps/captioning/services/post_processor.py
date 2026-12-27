"""
Post-Processing Service - Refines AI output for clean, human-readable results.
"""

import re
from collections import Counter

from ..ai.caption_model import clean_caption_text


def _has_keyword(text: str, keyword: str) -> bool:
    return bool(re.search(rf'\b{re.escape(keyword)}\b', text, flags=re.IGNORECASE))


class PostProcessor:
    """
    Post-processing for AI analysis results.
    Converts raw model output into clean, accurate, human-readable descriptions.
    """

    MIN_CONFIDENCE_THRESHOLD = 0.3

    SCENE_TYPES = {
        'poster': ['movie', 'film', 'poster', 'cinema', 'trailer', 'battalion', 'teaser', 'directed', 'starring', 'presents', 'in cinemas'],
        'screenshot': ['screenshot', 'screen shot', 'dashboard', 'upload', 'history', 'login', 'browser', 'ask gemini', 'processing...', 'kb', 'png'],
        'classroom': ['classroom', 'school', 'student', 'teacher', 'chalkboard', 'blackboard', 'whiteboard', 'lesson'],
        'office': ['office', 'computer', 'laptop', 'desk', 'meeting', 'workstation', 'conference', 'keyboard', 'monitor'],
        'restaurant': ['restaurant', 'cafe', 'coffee', 'latte', 'espresso', 'dining table', 'menu', 'dish', 'meal', 'waiter', 'pizza', 'cup'],
        'road': ['road', 'street', 'highway', 'car', 'vehicle', 'traffic', 'traffic light', 'sidewalk', 'crosswalk', 'bus', 'truck'],
        'market': ['market', 'shop', 'store', 'shelf', 'grocery', 'supermarket', 'shopping'],
        'sports': ['sports', 'stadium', 'player', 'field', 'tennis racket', 'sports ball', 'basketball', 'soccer', 'skateboard', 'surfboard', 'skis'],
        'graphic': ['logo', 'diagram', 'flowchart', 'chart', 'graph', 'banner', 'infographic', 'interface', 'icon', 'webpage'],
        'nature': ['forest', 'mountain', 'river', 'lake', 'beach', 'ocean', 'flower', 'plant', 'park', 'garden', 'tree', 'grass', 'rain', 'landscape', 'sunset', 'sunrise'],
        'home': ['living room', 'kitchen', 'bedroom', 'bathroom', 'couch', 'sofa', 'bed', 'oven', 'refrigerator', 'sink'],
        'indoor': ['room', 'indoor', 'interior', 'wall', 'ceiling', 'floor', 'furniture', 'chair', 'table', 'lamp'],
        'outdoor': ['outdoor', 'outside', 'sky', 'cloud', 'building', 'house', 'city', 'urban', 'bridge', 'bench'],
    }

    def process_caption(self, caption, detections, ocr_text, scene_info, clarity_data=None, ocr_available=True):
        """Process and refine captions, scene classification, warnings, and summary."""
        clean_caption = clean_caption_text(caption)
        filtered_detections = self._filter_weak_detections(detections)
        scene_type = self._classify_scene_type(clean_caption, filtered_detections, ocr_text)
        short_caption = self._generate_short_caption(clean_caption, filtered_detections)
        detailed_caption = self._generate_detailed_caption(
            clean_caption, filtered_detections, ocr_text, scene_info
        )
        object_counts = self._calculate_object_counts(filtered_detections)
        warnings = self._generate_warnings(
            clean_caption, filtered_detections, ocr_text, clarity_data, ocr_available=ocr_available
        )
        summary = self._generate_summary(
            clean_caption, scene_type, filtered_detections, ocr_text
        )

        return {
            'caption': clean_caption,
            'short_caption': short_caption,
            'detailed_caption': detailed_caption,
            'scene_type': scene_type,
            'object_counts': object_counts,
            'warnings': warnings,
            'summary': summary,
        }

    def _remove_repeated_words(self, text):
        return clean_caption_text(text)

    def _filter_weak_detections(self, detections):
        if not detections:
            return []
        return [d for d in detections if d.get('confidence', 0) >= self.MIN_CONFIDENCE_THRESHOLD]

    def _calculate_object_counts(self, detections):
        if not detections:
            return []
        label_counts = Counter(d.get('label', 'unknown') for d in detections)
        result = []
        for label, count in label_counts.most_common():
            confs = [d['confidence'] for d in detections if d.get('label') == label]
            result.append({
                'name': label,
                'count': count,
                'confidence': round(sum(confs) / len(confs), 3) if confs else 0.0,
            })
        return result

    def _generate_short_caption(self, raw_caption, detections):
        if not raw_caption:
            if detections:
                top_objects = list(dict.fromkeys(d['label'] for d in detections[:3]))
                return f"Image showing {', '.join(top_objects)}"
            return 'Image content'

        caption = raw_caption.strip().rstrip('.')
        if len(caption) > 120:
            truncated = caption[:120]
            last_space = truncated.rfind(' ')
            caption = (truncated[:last_space] if last_space > 60 else truncated).rstrip(' ,;:') + '...'
        return caption

    def _generate_detailed_caption(self, raw_caption, detections, ocr_text, scene_info):
        parts = []

        if raw_caption:
            sent = raw_caption.strip()
            if not sent.endswith(('.', '!', '?')):
                sent += '.'
            parts.append(capitalize_first(sent))

        if detections:
            counts = Counter(d.get('label', d.get('name', 'object')) for d in detections)
            items = [f"{c} {lbl}s" if c > 1 else f"{lbl}" for lbl, c in counts.most_common(5)]
            if len(items) == 1:
                parts.append(f"Detected object in the frame: {items[0]}.")
            elif len(items) == 2:
                parts.append(f"Key detected elements include {items[0]} and {items[1]}.")
            else:
                parts.append(f"Key detected elements include {', '.join(items[:-1])}, and {items[-1]}.")

        if ocr_text and len(ocr_text.strip()) >= 2:
            snippet = ocr_text.replace('\n', ' ').strip()
            if len(snippet) > 90:
                parts.append(f"Visible text was extracted from the image (\"{truncate(snippet, 90)}\").")
            else:
                parts.append(f"Visible text reads: \"{snippet}\".")

        if scene_info and scene_info.get('scene_summary'):
            summary = scene_info['scene_summary'].strip()
            if summary and summary.lower() not in ' '.join(parts).lower():
                parts.append(summary)

        if not parts:
            return 'Visual analysis completed.'

        return ' '.join(parts[:4])

    def _classify_scene_type(self, caption, detections, ocr_text):
        all_text = ' '.join([
            caption or '',
            ' '.join(d.get('label', d.get('name', '')) for d in detections),
            (ocr_text or '')[:200],
        ])

        scores = {}
        for scene_type, keywords in self.SCENE_TYPES.items():
            score = sum(1 for kw in keywords if _has_keyword(all_text, kw))
            if score > 0:
                scores[scene_type] = score

        if scores:
            priority = ('poster', 'screenshot', 'classroom', 'office', 'restaurant', 'road', 'graphic', 'sports')
            best_type = max(scores, key=lambda k: (scores[k], k in priority))
            return self._format_scene_type(best_type)

        return 'General Scene'

    def _format_scene_type(self, scene_type):
        type_labels = {
            'poster': 'Movie / Promotional Poster',
            'screenshot': 'Screenshot / App UI',
            'indoor': 'Indoor Environment',
            'outdoor': 'Outdoor Environment',
            'classroom': 'Classroom Setting',
            'office': 'Office / Workspace',
            'road': 'Roadside / Street Scene',
            'market': 'Market / Store Setting',
            'home': 'Home / Residential Setting',
            'nature': 'Natural Landscape',
            'restaurant': 'Cafe / Dining Setting',
            'sports': 'Sports / Recreation Area',
            'graphic': 'Graphic / Digital Media',
        }
        return type_labels.get(scene_type, scene_type.title())

    def _generate_warnings(self, caption, detections, ocr_text, clarity_data=None, ocr_available=True):
        warnings = []

        if clarity_data:
            if clarity_data.get('blur_estimate') == 'High':
                warnings.append({
                    'type': 'blur',
                    'message': 'Noticeable blur detected — fine details and text may be harder to recognize.',
                })
            if clarity_data.get('brightness_level') == 'Very Low':
                warnings.append({
                    'type': 'low_light',
                    'message': 'Very low brightness detected — dark regions may reduce object detection accuracy.',
                })
            elif clarity_data.get('contrast_quality') == 'Low':
                warnings.append({
                    'type': 'low_contrast',
                    'message': 'Low image contrast detected — visual separation between elements is limited.',
                })

        if caption and 'unavailable' in caption.lower():
            warnings.append({
                'type': 'fallback_caption',
                'message': 'The captioning AI model was unavailable and a visual fallback description was used.',
            })

        if detections:
            avg_conf = sum(d.get('confidence', 0) for d in detections) / len(detections)
            if avg_conf < 0.55:
                warnings.append({
                    'type': 'low_confidence',
                    'message': 'Object detection confidence is relatively low for this image.',
                })

        if ocr_text and len(ocr_text.strip()) < 4:
            warnings.append({
                'type': 'small_text',
                'message': 'Very little text was detected — small or stylized fonts may be partially missed.',
            })

        if not ocr_available:
            warnings.append({
                'type': 'ocr_unavailable',
                'message': 'Local OCR engine is not installed (install Tesseract OCR or complete EasyOCR models to extract text from images).',
            })

        return warnings

    def _generate_summary(self, clean_caption, scene_type, detections, ocr_text):
        parts = []
        if scene_type:
            parts.append(f"This appears to be a {scene_type.lower()}")

        if detections:
            counts = Counter(d.get('name', d.get('label', 'object')) for d in detections)
            top_items = [f"{c} {lbl}s" if c > 1 else f"a {lbl}" for lbl, c in counts.most_common(3)]
            if len(top_items) == 1:
                parts.append(f"featuring {top_items[0]}")
            elif len(top_items) == 2:
                parts.append(f"featuring {top_items[0]} and {top_items[1]}")
            else:
                parts.append(f"featuring {', '.join(top_items[:-1])}, and {top_items[-1]}")
        elif clean_caption:
            parts.append(f"depicting \"{clean_caption.rstrip('.')}\"")

        if ocr_text and len(ocr_text.strip()) > 2:
            parts.append("with readable text present")

        summary = ' '.join(parts).strip()
        if not summary:
            return clean_caption or 'Image content analysis complete.'
        return summary if summary.endswith('.') else summary + '.'

    def generate_fallback_message(self, reason):
        fallbacks = {
            'low_confidence': 'The image content is partially unclear due to low resolution or blur. Some details may be inaccurate.',
            'no_content': 'Unable to analyze image content. Please try with a clearer image.',
            'processing_error': 'An error occurred during analysis. Please try again.',
            'low_light': 'The image appears to be taken in low light conditions, which may affect analysis accuracy.',
        }
        return fallbacks.get(reason, 'Analysis completed with limited confidence.')


def capitalize_first(text):
    if not text:
        return text
    return text[0].upper() + text[1:] if len(text) > 1 else text.upper()


def truncate(text, max_length):
    if not text or len(text) <= max_length:
        return text
    return text[:max_length - 3].rstrip() + '...'
