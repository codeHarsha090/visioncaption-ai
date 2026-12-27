"""
Scene Understanding - Scene context, activity recognition, and spatial reasoning.

Uses word-boundary matching and consistent [x1, y1, x2, y2] bounding boxes.
"""

import re
from collections import Counter

import numpy as np
from PIL import Image


def _has_keyword(text: str, keyword: str) -> bool:
    return bool(re.search(rf'\b{re.escape(keyword)}\b', text, flags=re.IGNORECASE))


class SceneUnderstanding:
    """Scene understanding and spatial reasoning module."""

    ACTIVITY_KEYWORDS = {
        'walking': ['street', 'sidewalk', 'path', 'walking', 'pedestrian', 'strolling'],
        'cooking': ['kitchen', 'stove', 'oven', 'cooking', 'chef', 'pan', 'pot'],
        'cycling': ['bicycle', 'bike', 'cycling', 'cyclist', 'helmet'],
        'working on computer': ['laptop', 'keyboard', 'computer', 'monitor', 'mouse', 'typing'],
        'driving': ['car', 'truck', 'bus', 'vehicle', 'traffic', 'highway', 'driving'],
        'reading': ['book', 'newspaper', 'magazine', 'reading'],
        'dining': ['food', 'plate', 'fork', 'knife', 'bowl', 'pizza', 'sandwich', 'cake', 'dining table', 'cup'],
        'playing sports': ['sports ball', 'tennis racket', 'baseball bat', 'skateboard', 'surfboard', 'skis', 'snowboard', 'frisbee', 'kite'],
        'relaxing': ['couch', 'sofa', 'bed', 'chair', 'bench', 'lounging', 'sitting'],
        'traveling': ['airplane', 'train', 'boat', 'suitcase', 'backpack', 'luggage'],
    }

    INDOOR_KEYWORDS = [
        'room', 'wall', 'ceiling', 'floor', 'furniture', 'chair', 'table', 'desk',
        'couch', 'sofa', 'bed', 'kitchen', 'bathroom', 'bedroom', 'office',
        'indoor', 'interior', 'refrigerator', 'microwave', 'oven', 'sink', 'tv',
        'laptop', 'keyboard', 'dining table', 'book', 'vase', 'lamp', 'curtain',
    ]
    OUTDOOR_KEYWORDS = [
        'sky', 'tree', 'cloud', 'building', 'street', 'road', 'park', 'garden',
        'outdoor', 'outside', 'beach', 'ocean', 'mountain', 'forest', 'field',
        'grass', 'rain', 'snow', 'car', 'truck', 'bus', 'traffic light', 'bench',
        'bird', 'bridge', 'river', 'lake', 'sunset', 'sunrise', 'field', 'battlefield',
    ]
    GRAPHIC_KEYWORDS = [
        'logo', 'diagram', 'chart', 'graph', 'screenshot', 'screen shot',
        'interface', 'poster', 'banner', 'icon', 'slide', 'infographic',
        'webpage', 'website', 'app', 'ui', 'document', 'flowchart', 'menu',
        'movie', 'film', 'dashboard',
    ]

    def analyze(self, image, caption, objects, ocr_text):
        """
        Analyze scene context, activities, and spatial relationships.
        """
        if isinstance(image, Image.Image):
            width, height = image.size
        else:
            height, width = image.shape[:2]

        obj_labels = [o['label'].lower() for o in objects]
        combined_text = ' '.join([caption or '', ' '.join(obj_labels), ocr_text or ''])

        indoor_score = sum(1 for kw in self.INDOOR_KEYWORDS if _has_keyword(combined_text, kw))
        outdoor_score = sum(1 for kw in self.OUTDOOR_KEYWORDS if _has_keyword(combined_text, kw))
        graphic_score = sum(1 for kw in self.GRAPHIC_KEYWORDS if _has_keyword(combined_text, kw))

        if graphic_score >= 2 or (graphic_score >= 1 and indoor_score == 0 and outdoor_score == 0):
            location = 'Digital / Graphic'
        elif outdoor_score > indoor_score:
            location = 'Outdoor'
        elif indoor_score > outdoor_score:
            location = 'Indoor'
        else:
            location = 'General'

        scene_summary = self._build_scene_summary(
            location=location,
            objects=objects,
            ocr_text=ocr_text,
            caption=caption,
        )
        activities = self._recognize_activities(combined_text, objects, caption or '')
        spatial_relations = self._build_spatial_relations(objects, (width, height))

        return {
            'location': location,
            'scene_summary': scene_summary,
            'activities': activities,
            'spatial_relations': spatial_relations,
        }

    def _build_scene_summary(self, location, objects, ocr_text, caption):
        summary_parts = [f"{location} scene"]

        if objects:
            counts = Counter(o['label'] for o in objects)
            formatted = [
                f"{count} {label}s" if count > 1 else f"1 {label}"
                for label, count in counts.most_common(4)
            ]
            if len(formatted) == 1:
                summary_parts.append(f"featuring {formatted[0]}")
            elif len(formatted) == 2:
                summary_parts.append(f"featuring {formatted[0]} and {formatted[1]}")
            else:
                summary_parts.append(f"featuring {', '.join(formatted[:-1])}, and {formatted[-1]}")
            remaining = len(counts) - 4
            if remaining > 0:
                summary_parts.append(f"(plus {remaining} more object type{'s' if remaining > 1 else ''})")
        elif caption:
            summary_parts.append("described primarily through global visual context")

        if ocr_text:
            snippet = ocr_text.replace('\n', ' ').strip()
            if len(snippet) > 45:
                summary_parts.append("with visible text/signage")
            else:
                summary_parts.append(f"with readable text \"{snippet}\"")

        return ' '.join(summary_parts).rstrip('.') + '.'

    def _recognize_activities(self, text, objects, caption):
        activities = []
        seen = set()
        object_labels = [o['label'].lower() for o in objects]
        label_set = set(object_labels)

        for activity, keywords in self.ACTIVITY_KEYWORDS.items():
            matched = [kw for kw in keywords if _has_keyword(text, kw)]
            if len(matched) >= 2:
                conf = round(min(0.92, 0.55 + len(matched) * 0.12), 2)
                activities.append({
                    'activity_name': activity.title(),
                    'confidence': conf,
                    'rationale': f"Inferred from visual cues: {', '.join(matched[:4])}",
                })
                seen.add(activity)

        # Focused single-label cues when no multi-cue match hit for that activity
        if 'person' in label_set:
            if ({'car', 'truck', 'bus', 'motorcycle'} & label_set) and 'driving' not in seen:
                activities.append({
                    'activity_name': 'Transportation',
                    'confidence': 0.72,
                    'rationale': 'Person detected alongside vehicle(s)',
                })
            elif 'bicycle' in label_set and 'cycling' not in seen:
                activities.append({
                    'activity_name': 'Cycling',
                    'confidence': 0.78,
                    'rationale': 'Person detected with a bicycle',
                })
            elif not activities:
                count = object_labels.count('person')
                activities.append({
                    'activity_name': 'Group Scene' if count >= 3 else 'Human Presence',
                    'confidence': 0.80,
                    'rationale': f"{count} person{'s' if count > 1 else ''} detected in the frame",
                })

        if ({'laptop', 'keyboard', 'monitor', 'tv'} & label_set) and 'working on computer' not in seen:
            activities.append({
                'activity_name': 'Screen / Computing',
                'confidence': 0.72,
                'rationale': 'Computing or display device detected',
            })

        if any(_has_keyword(caption, kw) for kw in ('logo', 'diagram', 'chart', 'flowchart', 'screenshot')):
            activities.append({
                'activity_name': 'Digital Media / Design',
                'confidence': 0.82,
                'rationale': 'Graphic, diagram, or interface layout identified',
            })

        activities.sort(key=lambda a: a['confidence'], reverse=True)
        return activities[:5]

    def _build_spatial_relations(self, objects, image_size):
        """
        Infer spatial relationships between detected objects using [x1, y1, x2, y2] boxes.
        Returns only relation values valid for SpatialRelation.relation choices.
        """
        relations = []
        if len(objects) < 2:
            return relations

        width, height = image_size
        candidates = objects[:6]
        seen_pairs = set()

        for i in range(len(candidates)):
            for j in range(i + 1, len(candidates)):
                obj1 = candidates[i]
                obj2 = candidates[j]
                b1 = obj1.get('bbox', [0, 0, 0, 0])
                b2 = obj2.get('bbox', [0, 0, 0, 0])
                if len(b1) != 4 or len(b2) != 4:
                    continue

                x1a, y1a, x2a, y2a = b1
                x1b, y1b, x2b, y2b = b2
                area1 = max(1.0, (x2a - x1a) * (y2a - y1a))
                area2 = max(1.0, (x2b - x1b) * (y2b - y1b))

                inter_x = max(0.0, min(x2a, x2b) - max(x1a, x1b))
                inter_y = max(0.0, min(y2a, y2b) - max(y1a, y1b))
                inter_area = inter_x * inter_y

                cx1, cy1 = (x1a + x2a) / 2.0, (y1a + y2a) / 2.0
                cx2, cy2 = (x1b + x2b) / 2.0, (y1b + y2b) / 2.0
                dx = cx2 - cx1
                dy = cy2 - cy1

                # Skip duplicate label-relation-label triples
                if obj1['label'] == obj2['label'] and (obj1['label'], 'same') in seen_pairs:
                    continue

                if inter_area / min(area1, area2) > 0.75:
                    if area1 < area2:
                        subj, rel, obj_name = obj1['label'], 'inside', obj2['label']
                    else:
                        subj, rel, obj_name = obj2['label'], 'inside', obj1['label']
                    conf = 0.78
                elif abs(dy) < height * 0.14 and abs(dx) < width * 0.45:
                    subj, rel, obj_name = obj1['label'], 'beside', obj2['label']
                    conf = 0.72
                elif y2a <= y1b + height * 0.08 and inter_x > 0:
                    subj, rel, obj_name = obj1['label'], 'on' if abs(y2a - y1b) < height * 0.08 else 'above', obj2['label']
                    conf = 0.70
                elif y2b <= y1a + height * 0.08 and inter_x > 0:
                    subj, rel, obj_name = obj2['label'], 'on' if abs(y2b - y1a) < height * 0.08 else 'above', obj1['label']
                    conf = 0.70
                elif dy > height * 0.14:
                    subj, rel, obj_name = obj1['label'], 'behind', obj2['label']
                    conf = 0.62
                elif dy < -height * 0.14:
                    subj, rel, obj_name = obj1['label'], 'in front of', obj2['label']
                    conf = 0.62
                else:
                    subj, rel, obj_name = obj1['label'], 'near', obj2['label']
                    conf = 0.60

                key = (subj, rel, obj_name)
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                if obj1['label'] == obj2['label']:
                    seen_pairs.add((obj1['label'], 'same'))

                relations.append({
                    'subject': subj,
                    'relation': rel,
                    'object': obj_name,
                    'confidence': conf,
                })
                if len(relations) >= 8:
                    return relations

        return relations
