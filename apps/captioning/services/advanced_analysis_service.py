"""
Advanced Analysis Module - Enhanced Image Analysis Service

This module provides advanced image analysis capabilities including:
- Color palette extraction with detailed analysis
- Theme identification and classification
- Dimensional measurements and aspect ratio calculations
- Structural blueprint/layout representation
- Comprehensive metadata and contextual information
- Effort estimation and complexity metrics
- Supplementary details and secondary attributes
- Deep descriptions with enhanced clarity
"""

import numpy as np
from PIL import Image
import cv2
from collections import Counter
import re
import math


class AdvancedAnalysisService:
    """
    Provides advanced image analysis capabilities beyond basic captioning.
    Handles color psychology, theme classification, complexity metrics,
    and detailed structural analysis.
    """
    
    # Theme classification mappings
    THEME_KEYWORDS = {
        'nature': ['tree', 'flower', 'forest', 'mountain', 'ocean', 'beach', 'sky', 'cloud', 
                   'grass', 'leaf', 'river', 'lake', 'sunset', 'sunrise', 'wildlife', 'bird'],
        'urban': ['building', 'city', 'street', 'road', 'car', 'bus', 'train', 'tower',
                  'skyscraper', 'architecture', 'urban', 'downtown', 'highway'],
        'indoor': ['room', 'house', 'kitchen', 'bedroom', 'office', 'living room', 'furniture',
                   'table', 'chair', 'desk', 'bed', 'couch', 'cabinet', 'interior'],
        'food': ['food', 'meal', 'dish', 'fruit', 'vegetable', 'coffee', 'tea', 'restaurant',
                 'kitchen', 'cooking', 'cake', 'bread', 'pizza', 'burger'],
        'people': ['person', 'man', 'woman', 'child', 'boy', 'girl', 'face', 'portrait',
                    'group', 'crowd', 'family', 'friends', 'team'],
        'technology': ['computer', 'phone', 'laptop', 'screen', 'keyboard', 'mouse', 'tv',
                       'camera', 'robot', 'device', 'electronics', 'digital'],
        'sports': ['ball', 'game', 'player', 'team', 'sport', 'football', 'soccer', 'basketball',
                   'tennis', 'golf', 'swimming', 'running', 'athlete'],
        'art': ['painting', 'art', 'drawing', 'sculpture', 'gallery', 'museum', 'creative',
                'design', 'colorful', 'abstract', 'artistic'],
        'fashion': ['clothing', 'dress', 'shirt', 'pants', 'shoes', 'fashion', 'style',
                    'accessory', 'jewelry', 'outfit', 'wear'],
        'medical': ['hospital', 'doctor', 'medical', 'health', 'patient', 'nurse', 'medicine',
                    'clinical', 'healthcare', 'treatment'],
        'entertainment': ['movie', 'film', 'poster', 'cinema', 'trailer', 'battalion',
                          'fights', 'actor', 'character', 'theater', 'series', 'show'],
        'interface': ['dashboard', 'upload', 'history', 'screenshot', 'browser', 'processing',
                      'button', 'menu', 'settings', 'profile', 'login'],
    }
    
    # Complexity indicators
    COMPLEXITY_PATTERNS = {
        'simple': ['single', 'one', 'alone', 'minimal', 'clean', 'plain', 'empty'],
        'moderate': ['few', 'some', 'couple', 'pair', 'two', 'three', 'balanced'],
        'complex': ['many', 'multiple', 'numerous', 'crowded', 'busy', 'varied', 'diverse', 'chaotic']
    }

    @staticmethod
    def _bbox_xyxy_to_geom(bbox):
        """Convert [x1, y1, x2, y2] bbox into (cx, cy, w, h, area)."""
        if not bbox or len(bbox) != 4:
            return 0.0, 0.0, 0.0, 0.0, 0.0
        x1, y1, x2, y2 = bbox
        w = max(0.0, float(x2) - float(x1))
        h = max(0.0, float(y2) - float(y1))
        cx = float(x1) + w / 2.0
        cy = float(y1) + h / 2.0
        return cx, cy, w, h, w * h
    
    def __init__(self):
        pass
    
    def analyze(self, image: Image.Image, detections: list, ocr_text: str, caption: str, scene_info: dict) -> dict:
        """
        Run comprehensive advanced analysis on the image.
        
        Args:
            image: PIL Image object
            detections: List of detected objects
            ocr_text: Extracted OCR text
            caption: Generated caption
            scene_info: Scene understanding info
            
        Returns:
            Dictionary with all advanced analysis results
        """
        image_array = np.array(image)
        height, width = image_array.shape[:2]
        
        # Run all analysis modules
        color_analysis = self._analyze_colors(image_array)
        metadata_analysis = self._analyze_metadata(image_array, image, source_format=None)
        theme_analysis = self._analyze_themes(
            detections, caption, scene_info, ocr_text=ocr_text,
            color_analysis=color_analysis, metadata_analysis=metadata_analysis,
        )
        dimensional_analysis = self._analyze_dimensions(image_array)
        structural_analysis = self._analyze_structure(image_array, detections)
        complexity_analysis = self._analyze_complexity(detections, ocr_text, color_analysis)
        supplementary_analysis = self._analyze_supplementary(
            detections, scene_info, caption=caption, metadata_analysis=metadata_analysis, color_analysis=color_analysis
        )
        
        # Generate deep description
        deep_description = self._generate_deep_description(
            caption=caption,
            color_analysis=color_analysis,
            theme_analysis=theme_analysis,
            dimensional_analysis=dimensional_analysis,
            complexity_analysis=complexity_analysis,
            scene_info=scene_info
        )
        
        return {
            'color_analysis': color_analysis,
            'theme_analysis': theme_analysis,
            'dimensional_analysis': dimensional_analysis,
            'structural_analysis': structural_analysis,
            'metadata_analysis': metadata_analysis,
            'complexity_analysis': complexity_analysis,
            'supplementary_analysis': supplementary_analysis,
            'deep_description': deep_description
        }
    
    def _analyze_colors(self, image_array: np.ndarray) -> dict:
        """
        Perform detailed color palette extraction and analysis.
        """
        # Ensure image has 3 channels (RGB)
        if len(image_array.shape) == 2:
            # Grayscale - convert to RGB
            image_array = np.stack([image_array] * 3, axis=-1)
        elif image_array.shape[2] == 4:
            # RGBA - convert to RGB
            image_array = image_array[:, :, :3]
        elif image_array.shape[2] == 1:
            # Single channel - convert to RGB
            image_array = np.concatenate([image_array] * 3, axis=2)
        
        # A small, evenly resampled image is enough for a representative palette.
        height, width = image_array.shape[:2]
        scale = min(1.0, 256 / max(height, width))
        if scale < 1:
            sample_width = max(1, int(width * scale))
            sample_height = max(1, int(height * scale))
            image_array = cv2.resize(
                image_array,
                (sample_width, sample_height),
                interpolation=cv2.INTER_AREA
            )

        pixels = image_array.reshape(-1, 3)
        total_pixels = len(pixels)
        
        # Extract dominant colors using k-means
        try:
            from sklearn.cluster import MiniBatchKMeans
            kmeans = MiniBatchKMeans(
                n_clusters=8,
                random_state=42,
                n_init=3,
                batch_size=1024,
                max_iter=100
            )
            kmeans.fit(pixels)
            centers = kmeans.cluster_centers_
            labels = kmeans.labels_
        except ImportError:
            centers = self._simple_color_sampling(image_array)
            labels = None
        
        colors = []
        for i, center in enumerate(centers):
            r, g, b = int(center[0]), int(center[1]), int(center[2])
            
            if labels is not None:
                count = np.sum(labels == i)
                percentage = (count / total_pixels) * 100
            else:
                percentage = 100.0 / len(centers)
            
            colors.append({
                'rgb': {'r': r, 'g': g, 'b': b},
                'hex': f"#{r:02x}{g:02x}{b:02x}",
                'name': self._get_color_name(r, g, b),
                'percentage': round(percentage, 2),
                'hsl': self._rgb_to_hsl(r, g, b)
            })
        
        # Sort by percentage
        colors.sort(key=lambda x: x['percentage'], reverse=True)
        
        # Calculate color harmony
        harmony = self._analyze_color_harmony(colors)
        
        # Analyze color temperature
        temperature = self._analyze_color_temperature(colors)
        
        # Extract color psychology
        psychology = self._analyze_color_psychology(colors)
        
        return {
            'palette': colors,
            'dominant_colors': colors[:3] if len(colors) >= 3 else colors,
            'color_count': len(colors),
            'harmony': harmony,
            'temperature': temperature,
            'psychology': psychology,
            'vibrancy_score': self._calculate_vibrancy(colors),
            'saturation_level': self._analyze_saturation(colors)
        }
    
    def _simple_color_sampling(self, image_array: np.ndarray) -> np.ndarray:
        """Simple color sampling when sklearn is not available."""
        h, w = image_array.shape[:2]
        regions = [
            image_array[:h//4, :w//4],
            image_array[:h//4, w*3//4:],
            image_array[h*3//4:, :w//4],
            image_array[h*3//4:, w*3//4:],
            image_array[h//4:3*h//4, w//4:3*w//4]
        ]
        centers = []
        for region in regions:
            avg = np.mean(region.reshape(-1, 3), axis=0)
            centers.append(avg)
        return np.array(centers)
    
    def _rgb_to_hsl(self, r: int, g: int, b: int) -> dict:
        """Convert RGB to HSL values."""
        r, g, b = r/255.0, g/255.0, b/255.0
        max_c = max(r, g, b)
        min_c = min(r, g, b)
        
        l = (max_c + min_c) / 2
        
        if max_c == min_c:
            h = s = 0
        else:
            d = max_c - min_c
            s = d / (2 - max_c - min_c) if l > 0.5 else d / (max_c + min_c)
            
            if max_c == r:
                h = ((g - b) / d + (6 if g < b else 0)) / 6
            elif max_c == g:
                h = ((b - r) / d + 2) / 6
            else:
                h = ((r - g) / d + 4) / 6
        
        return {
            'h': round(h * 360, 1),
            's': round(s * 100, 1),
            'l': round(l * 100, 1)
        }
    
    def _get_color_name(self, r: int, g: int, b: int) -> str:
        """Get human-readable color name with distinct dark shades."""
        brightness = (r + g + b) / 3.0
        if brightness < 24:
            return 'Jet Black'
        if brightness < 48 and max(r, g, b) - min(r, g, b) < 25:
            return 'Charcoal'

        colors = {
            'Dark Olive': ([35, 40, 25], [85, 95, 65]),
            'Dark Gray': ([45, 45, 45], [88, 88, 88]),
            'Gray': ([88, 88, 88], [135, 135, 135]),
            'Light Gray': ([120, 120, 120], [180, 180, 180]),
            'Silver': ([180, 180, 180], [220, 220, 220]),
            'White': ([220, 220, 220], [255, 255, 255]),
            'Crimson': ([200, 0, 0], [255, 50, 50]),
            'Red': ([200, 50, 50], [255, 100, 100]),
            'Maroon': ([100, 0, 0], [180, 50, 50]),
            'Orange Red': ([200, 50, 0], [255, 100, 50]),
            'Orange': ([220, 130, 0], [255, 180, 80]),
            'Amber': ([220, 180, 0], [255, 220, 80]),
            'Gold': ([200, 180, 0], [255, 220, 100]),
            'Yellow': ([220, 220, 0], [255, 255, 100]),
            'Lime': ([150, 220, 0], [200, 255, 100]),
            'Green': ([0, 180, 0], [100, 255, 100]),
            'Teal': ([0, 180, 150], [80, 220, 200]),
            'Cyan': ([0, 200, 200], [80, 255, 255]),
            'Sky Blue': ([100, 200, 220], [150, 240, 255]),
            'Blue': ([0, 50, 180], [80, 120, 255]),
            'Navy': ([0, 0, 80], [40, 60, 150]),
            'Indigo': ([80, 0, 180], [120, 80, 255]),
            'Purple': ([140, 0, 200], [180, 100, 255]),
            'Violet': ([160, 80, 220], [200, 150, 255]),
            'Magenta': ([180, 0, 180], [255, 100, 255]),
            'Pink': ([220, 120, 180], [255, 180, 220]),
            'Rose': ([220, 80, 130], [255, 150, 180]),
            'Brown': ([100, 50, 20], [180, 120, 80]),
            'Tan': ([180, 150, 100], [220, 200, 150]),
            'Beige': ([210, 200, 170], [240, 235, 210]),
            'Cream': ([240, 235, 210], [255, 250, 235]),
            'Coral': ([220, 100, 80], [255, 150, 130]),
            'Salmon': ([220, 120, 100], [255, 160, 140]),
            'Olive': ([100, 120, 0], [150, 160, 80]),
        }
        
        brightness = (r + g + b) / 3
        
        for name, (lower, upper) in colors.items():
            if lower[0] <= r <= upper[0] and lower[1] <= g <= upper[1] and lower[2] <= b <= upper[2]:
                return name
        
        # Fallback
        if brightness < 40:
            return 'Near Black'
        elif brightness > 220:
            return 'Near White'
        elif r > g and r > b:
            return 'Reddish'
        elif g > r and g > b:
            return 'Greenish'
        elif b > r and b > g:
            return 'Bluish'
        else:
            return 'Neutral Gray'
    
    def _analyze_color_harmony(self, colors: list) -> dict:
        """Analyze color harmony patterns."""
        if len(colors) < 2:
            return {'type': 'Monochromatic', 'description': 'Single color dominance'}
        
        # Calculate average hue
        hues = [c['hsl']['h'] for c in colors if c['hsl']['s'] > 10]
        
        if not hues:
            return {'type': 'Achromatic', 'description': 'No distinct hue pattern'}
        
        # Check for harmony types (accounting for circular hue wraparound at 0/360)
        sorted_hues = sorted(hues)
        if len(sorted_hues) == 1:
            hue_range = 0.0
        else:
            gaps = [sorted_hues[i + 1] - sorted_hues[i] for i in range(len(sorted_hues) - 1)]
            gaps.append((360.0 - sorted_hues[-1]) + sorted_hues[0])
            hue_range = 360.0 - max(gaps)
        
        if hue_range < 30:
            harmony_type = 'Monochromatic'
            description = 'Colors share similar hues, creating a unified look'
        elif 150 <= hue_range <= 180:
            harmony_type = 'Complementary'
            description = 'Colors opposite on color wheel create high contrast'
        elif 60 <= hue_range <= 120:
            harmony_type = 'Analogous'
            description = 'Colors adjacent on color wheel, harmonious blend'
        elif 120 <= hue_range <= 150:
            harmony_type = 'Triadic'
            description = 'Three colors evenly spaced, vibrant and balanced'
        else:
            harmony_type = 'Complex'
            description = 'Varied color distribution with diverse hues'
        
        return {
            'type': harmony_type,
            'description': description,
            'hue_variance': round(hue_range, 1)
        }
    
    def _analyze_color_temperature(self, colors: list) -> dict:
        """Analyze color temperature (warm vs cool)."""
        warm_count = 0
        cool_count = 0
        neutral_count = 0
        
        warm_colors = ['Red', 'Orange', 'Yellow', 'Gold', 'Amber', 'Coral', 'Salmon', 'Rose', 'Pink', 'Crimson', 'Maroon']
        cool_colors = ['Blue', 'Navy', 'Cyan', 'Teal', 'Green', 'Indigo', 'Violet', 'Purple', 'Sky Blue']
        
        for color in colors:
            name = color['name']
            if any(w in name for w in warm_colors):
                warm_count += color['percentage']
            elif any(c in name for c in cool_colors):
                cool_count += color['percentage']
            else:
                neutral_count += color['percentage']
        
        if warm_count > cool_count + 20:
            temperature = 'Warm'
            description = 'Dominant warm tones create energetic, inviting atmosphere'
        elif cool_count > warm_count + 20:
            temperature = 'Cool'
            description = 'Dominant cool tones convey calm, professional mood'
        elif neutral_count > 50:
            temperature = 'Neutral'
            description = 'Balanced neutral palette, versatile and timeless'
        else:
            temperature = 'Balanced'
            description = 'Mix of warm and cool tones creates visual equilibrium'
        
        return {
            'temperature': temperature,
            'description': description,
            'warm_percentage': round(warm_count, 1),
            'cool_percentage': round(cool_count, 1),
            'neutral_percentage': round(neutral_count, 1)
        }
    
    def _analyze_color_psychology(self, colors: list) -> dict:
        """Analyze psychological effects of color palette."""
        psychological_effects = []
        
        color_meanings = {
            'Red': 'Energy, passion, excitement, urgency',
            'Orange': 'Creativity, enthusiasm, warmth, playfulness',
            'Yellow': 'Optimism, happiness, attention, warning',
            'Green': 'Nature, growth, harmony, health, money',
            'Blue': 'Trust, professionalism, calm, serenity',
            'Purple': 'Luxury, royalty, creativity, mystery',
            'Pink': 'Romance, femininity, sweetness, nurturing',
            'Brown': 'Stability, reliability, earthiness, warmth',
            'Black': 'Sophistication, elegance, power, mystery',
            'White': 'Purity, cleanliness, simplicity, clarity',
            'Gray': 'Balance, neutrality, professionalism',
        }
        
        for color in colors[:4]:
            name = color['name']
            for key, meaning in color_meanings.items():
                if key in name:
                    psychological_effects.append({
                        'color': name,
                        'meaning': meaning,
                        'percentage': color['percentage']
                    })
                    break
        
        return {
            'effects': psychological_effects,
            'primary_mood': psychological_effects[0]['meaning'].split(',')[0] if psychological_effects else 'Neutral'
        }
    
    def _calculate_vibrancy(self, colors: list) -> dict:
        """Calculate color vibrancy score."""
        saturations = [c['hsl']['s'] for c in colors if c['hsl']['l'] > 20 and c['hsl']['l'] < 80]
        
        if not saturations:
            return {'score': 0, 'level': 'None', 'description': 'No vibrant colors detected'}
        
        avg_saturation = sum(saturations) / len(saturations)
        
        if avg_saturation > 60:
            level = 'High'
            description = 'Vibrant, eye-catching color palette'
        elif avg_saturation > 40:
            level = 'Medium'
            description = 'Moderately saturated, balanced appearance'
        else:
            level = 'Low'
            description = 'Muted, subtle color palette'
        
        return {
            'score': round(avg_saturation, 1),
            'level': level,
            'description': description
        }
    
    def _analyze_saturation(self, colors: list) -> str:
        """Analyze overall saturation level."""
        saturations = [c['hsl']['s'] for c in colors if c['hsl']['l'] > 10]
        
        if not saturations:
            return 'Achromatic'
        
        avg = sum(saturations) / len(saturations)
        
        if avg > 70:
            return 'Highly Saturated'
        elif avg > 40:
            return 'Moderately Saturated'
        elif avg > 20:
            return 'Desaturated'
        else:
            return 'Muted/Grayscale'
    
    def _analyze_themes(self, detections: list, caption: str, scene_info: dict,
                        ocr_text: str = '', color_analysis: dict = None, metadata_analysis: dict = None) -> dict:
        """Identify and classify themes, mood, and visual style using text + visual cues."""
        all_labels = [d['label'].lower() for d in detections]
        caption_lower = (caption or '').lower()
        ocr_lower = (ocr_text or '').lower()
        scene_summary = scene_info.get('scene_summary', '').lower()

        combined_text = ' '.join(all_labels + [caption_lower, ocr_lower, scene_summary])

        # Score each theme with word boundaries
        theme_scores = {}
        for theme, keywords in self.THEME_KEYWORDS.items():
            score = sum(
                1 for kw in keywords
                if re.search(rf'\b{re.escape(kw)}\b', combined_text)
            )
            if score > 0:
                theme_scores[theme] = score

        # Boost entertainment/interface when strong visual/text cues match
        if theme_scores:
            sorted_themes = sorted(theme_scores.items(), key=lambda x: x[1], reverse=True)
            primary_theme = sorted_themes[0][0]
            secondary_themes = [t[0] for t in sorted_themes[1:4]] if len(sorted_themes) > 1 else []
        else:
            primary_theme = 'general'
            secondary_themes = []

        theme_descriptions = {
            'nature': 'Natural outdoor environment with elements like plants, landscapes, or wildlife',
            'urban': 'City or metropolitan area featuring buildings, vehicles, and infrastructure',
            'indoor': 'Interior space showing furniture, appliances, or domestic activities',
            'food': 'Culinary subject featuring food items, meals, or dining settings',
            'people': 'Human subjects captured in portrait, group, or candid settings',
            'technology': 'Digital devices, electronics, or technological interfaces',
            'sports': 'Athletic activities, sports equipment, or competitive events',
            'art': 'Creative artwork, designs, or visually artistic compositions',
            'fashion': 'Clothing, accessories, or style-related content',
            'medical': 'Healthcare, medical facilities, or health-related content',
            'entertainment': 'Movie, film, poster, or entertainment-related visual media',
            'interface': 'Software dashboard, app screen, or digital user interface',
            'general': 'General visual content composed of mixed elements',
        }

        brightness = (metadata_analysis or {}).get('statistics', {}).get('mean_brightness', 120)
        contrast = (metadata_analysis or {}).get('statistics', {}).get('std_deviation', 45)
        vibrancy = (color_analysis or {}).get('vibrancy_score', {}).get('score', 35)
        temp = (color_analysis or {}).get('temperature', {}).get('temperature', 'Neutral')

        return {
            'primary_theme': primary_theme,
            'primary_description': theme_descriptions.get(primary_theme, 'General visual content'),
            'secondary_themes': secondary_themes,
            'theme_scores': theme_scores,
            'confidence': min(0.95, 0.52 + (len(theme_scores) * 0.14)) if theme_scores else 0.35,
            'mood': self._infer_mood(theme_scores, detections, combined_text, brightness, contrast, vibrancy, temp),
            'style': self._infer_style(theme_scores, combined_text, brightness, contrast),
        }

    def _infer_mood(self, theme_scores: dict, detections: list, combined_text: str = '',
                    brightness: float = 120, contrast: float = 45, vibrancy: float = 35, temp: str = 'Neutral') -> dict:
        """Infer realistic mood from actual brightness, contrast, color, and semantic cues."""
        dramatic_words = ('fight', 'fights', 'battle', 'war', 'battalion', 'blood', 'dark', 'storm', 'alone', 'rain', 'shadow', 'danger', 'movie', 'poster')
        cozy_words = ('coffee', 'cup', 'latte', 'tea', 'cake', 'bread', 'food', 'cafe', 'dining')
        happy_words = ('smile', 'happy', 'celebration', 'party', 'sunny', 'beach', 'flower')

        if 'interface' in theme_scores or any(w in combined_text for w in ('screenshot', 'dashboard', 'diagram', 'flowchart')):
            return {'mood': 'Analytical / Clean', 'description': 'Structured interface or informational layout'}
        if any(w in combined_text for w in dramatic_words) and brightness < 110:
            return {'mood': 'Dramatic / Intense', 'description': 'Dark, high-impact visual tone evoking tension and drama'}
        if brightness < 65:
            if contrast > 45:
                return {'mood': 'Moody / Dramatic', 'description': 'Low-key lighting with strong contrast creates a dramatic feel'}
            return {'mood': 'Somber / Dark', 'description': 'Predominantly dark tones evoke a subdued atmosphere'}
        if any(w in combined_text for w in happy_words) and brightness > 110:
            return {'mood': 'Bright & Cheerful', 'description': 'Positive visual cues and balanced light convey warmth'}
        if 'food' in theme_scores or any(w in combined_text for w in cozy_words):
            return {'mood': 'Warm & Inviting', 'description': 'Culinary subjects create an inviting, comforting mood'}
        if 'nature' in theme_scores and brightness >= 100:
            return {'mood': 'Calm & Serene', 'description': 'Natural scenery evokes calmness and balance'}
        if vibrancy > 55 and temp == 'Warm':
            return {'mood': 'Vibrant & Energetic', 'description': 'Rich warm saturation produces a lively atmosphere'}
        if len(detections) >= 8:
            return {'mood': 'Busy / Energetic', 'description': 'Many elements create a dynamic, active frame'}
        return {'mood': 'Balanced / Neutral', 'description': 'Even visual tone without extreme lighting contrast'}

    def _infer_style(self, theme_scores: dict, caption: str, brightness: float = 120, contrast: float = 45) -> dict:
        """Infer visual style from themes, text cues, and lighting."""
        styles = []
        caption_lower = (caption or '').lower()

        if 'entertainment' in theme_scores or any(w in caption_lower for w in ('poster', 'movie', 'film', 'cinema')):
            styles.append('Cinematic Poster' if brightness < 110 else 'Promotional Graphic')
        if 'interface' in theme_scores or any(w in caption_lower for w in ('screenshot', 'dashboard', 'webpage')):
            styles.append('Digital UI / Screenshot')
        if 'art' in theme_scores:
            styles.append('Artistic')
        if 'nature' in theme_scores:
            styles.append('Naturalistic')
        if 'food' in theme_scores:
            styles.append('Editorial / Lifestyle')
        if 'minimal' in caption_lower or 'simple' in caption_lower:
            styles.append('Minimalist')
        if 'vintage' in caption_lower or 'old' in caption_lower:
            styles.append('Vintage')
        if brightness < 75 and contrast > 45 and 'Low-Key' not in styles:
            styles.append('Low-Key Dramatic')

        return {
            'style_tags': styles[:3] if styles else ['Standard Photography'],
            'primary_style': styles[0] if styles else 'Standard Photography',
        }
    
    def _analyze_dimensions(self, image_array: np.ndarray) -> dict:
        """Perform precise dimensional analysis."""
        height, width = image_array.shape[:2]
        total_pixels = width * height
        
        # Aspect ratio calculation
        aspect_ratio = width / height if height > 0 else 1
        
        # Aspect ratio classification
        if 0.99 <= aspect_ratio <= 1.01:
            orientation = 'Square'
            aspect_category = '1:1'
        elif aspect_ratio > 1:
            orientation = 'Landscape'
            # Find closest standard ratio
            ratios = {
                '4:3': 4/3, '16:10': 16/10, '16:9': 16/9, '21:9': 21/9,
                '3:2': 3/2, '5:4': 5/4
            }
            closest = min(ratios.items(), key=lambda x: abs(aspect_ratio - x[1]))
            aspect_category = closest[0]
        else:
            orientation = 'Portrait'
            ratios = {'3:4': 3/4, '9:16': 9/16, '2:3': 2/3, '4:5': 4/5}
            closest = min(ratios.items(), key=lambda x: abs(aspect_ratio - x[1]))
            aspect_category = closest[0]
        
        # Resolution category
        if total_pixels >= 3840 * 2160:
            resolution_category = '4K Ultra HD'
            resolution_detail = 'Ultra high definition'
        elif total_pixels >= 2560 * 1440:
            resolution_category = '2K QHD'
            resolution_detail = 'Quad high definition'
        elif total_pixels >= 1920 * 1080:
            resolution_category = 'Full HD'
            resolution_detail = 'Standard high definition'
        elif total_pixels >= 1280 * 720:
            resolution_category = 'HD'
            resolution_detail = 'High definition'
        elif total_pixels >= 640 * 480:
            resolution_category = 'SD'
            resolution_detail = 'Standard definition'
        else:
            resolution_category = 'Low'
            resolution_detail = 'Below standard resolution'
        
        # Megapixel calculation
        megapixels = total_pixels / 1_000_000
        
        # Print size estimation (at 300 DPI)
        print_width = width / 300
        print_height = height / 300
        
        return {
            'width': width,
            'height': height,
            'total_pixels': total_pixels,
            'megapixels': round(megapixels, 2),
            'aspect_ratio': round(aspect_ratio, 3),
            'aspect_ratio_decimal': round(aspect_ratio, 2),
            'aspect_category': aspect_category,
            'orientation': orientation,
            'resolution_category': resolution_category,
            'resolution_detail': resolution_detail,
            'resolution_string': f"{width} × {height}",
            'print_size_inches': {
                'at_300dpi': f"{print_width:.1f}\" × {print_height:.1f}\"",
                'at_150dpi': f"{print_width*2:.1f}\" × {print_height*2:.1f}\"",
                'at_72dpi': f"{print_width*4.17:.1f}\" × {print_height*4.17:.1f}\""
            },
            'megapixel_category': self._get_mp_category(megapixels)
        }
    
    def _get_mp_category(self, mp: float) -> str:
        """Get megapixel category label."""
        if mp >= 40:
            return 'Professional/Commercial'
        elif mp >= 24:
            return 'High Resolution'
        elif mp >= 12:
            return 'Standard'
        elif mp >= 5:
            return 'Medium'
        else:
            return 'Low Resolution'
    
    def _analyze_structure(self, image_array: np.ndarray, detections: list) -> dict:
        """Analyze structural layout and composition."""
        height, width = image_array.shape[:2]
        
        # Divide into grid zones
        h_thirds = height // 3
        w_thirds = width // 3
        
        # Analyze composition distribution
        zone_density = {
            'top_left': self._calculate_zone_density(image_array, 0, 0, h_thirds, w_thirds),
            'top_center': self._calculate_zone_density(image_array, 0, w_thirds, h_thirds, w_thirds*2),
            'top_right': self._calculate_zone_density(image_array, 0, w_thirds*2, h_thirds, width),
            'mid_left': self._calculate_zone_density(image_array, h_thirds, 0, h_thirds*2, w_thirds),
            'mid_center': self._calculate_zone_density(image_array, h_thirds, w_thirds, h_thirds*2, w_thirds*2),
            'mid_right': self._calculate_zone_density(image_array, h_thirds, w_thirds*2, h_thirds*2, width),
            'bottom_left': self._calculate_zone_density(image_array, h_thirds*2, 0, height, w_thirds),
            'bottom_center': self._calculate_zone_density(image_array, h_thirds*2, w_thirds, height, w_thirds*2),
            'bottom_right': self._calculate_zone_density(image_array, h_thirds*2, w_thirds*2, height, width)
        }
        
        # Find focal point zone
        max_density_zone = max(zone_density.items(), key=lambda x: x[1])
        
        # Analyze rule of thirds alignment
        thirds_analysis = self._analyze_rule_of_thirds(detections, width, height)
        
        # Analyze visual balance
        balance_analysis = self._analyze_visual_balance(detections, width, height)
        
        # Analyze depth
        depth_analysis = self._analyze_depth(image_array)
        
        return {
            'zone_densities': zone_density,
            'primary_focus_zone': max_density_zone[0],
            'focal_density': max_density_zone[1],
            'rule_of_thirds': thirds_analysis,
            'visual_balance': balance_analysis,
            'depth_analysis': depth_analysis,
            'composition_type': self._determine_composition_type(detections, width, height),
            'layout_description': self._generate_layout_description(zone_density, thirds_analysis)
        }
    
    def _calculate_zone_density(self, image_array: np.ndarray, y1: int, x1: int, y2: int, x2: int) -> float:
        """Calculate edge density in a zone (proxy for detail/complexity)."""
        zone = image_array[y1:y2, x1:x2]
        if zone.size == 0:
            return 0.0
        
        gray = cv2.cvtColor(zone, cv2.COLOR_RGB2GRAY) if len(zone.shape) == 3 else zone
        edges = cv2.Canny(gray, 50, 150)
        density = np.sum(edges > 0) / edges.size
        return round(density * 100, 2)
    
    def _analyze_rule_of_thirds(self, detections: list, width: int, height: int) -> dict:
        """Analyze alignment with rule of thirds."""
        if not detections:
            return {'alignment_score': 0, 'aligned_points': [], 'description': 'No objects to analyze'}
        
        # Third lines
        v_thirds = [width/3, 2*width/3]
        h_thirds = [height/3, 2*height/3]
        
        aligned_points = []
        
        for det in detections:
            center_x, center_y, _, _, _ = self._bbox_xyxy_to_geom(det.get('bbox', [0, 0, 0, 0]))

            # Check if center is near third lines
            tolerance_x = width * 0.07
            tolerance_y = height * 0.07
            for vt in v_thirds:
                if abs(center_x - vt) < tolerance_x:
                    aligned_points.append({
                        'object': det['label'],
                        'type': 'vertical',
                        'line': f"{int(vt)}px"
                    })
            for ht in h_thirds:
                if abs(center_y - ht) < tolerance_y:
                    aligned_points.append({
                        'object': det['label'],
                        'type': 'horizontal',
                        'line': f"{int(ht)}px"
                    })
        
        alignment_score = min(100, len(aligned_points) * 25)
        
        return {
            'alignment_score': alignment_score,
            'aligned_points': aligned_points,
            'description': 'Strong thirds alignment' if alignment_score > 50 else 'Organic composition'
        }
    
    def _analyze_visual_balance(self, detections: list, width: int, height: int) -> dict:
        """Analyze visual weight distribution."""
        if not detections:
            return {'balance_score': 50, 'left_weight': 0, 'right_weight': 0, 'type': 'Unknown'}
        
        left_weight = 0
        right_weight = 0
        
        for det in detections:
            center_x, _, _, _, weight = self._bbox_xyxy_to_geom(det.get('bbox', [0, 0, 0, 0]))

            if center_x < width / 2:
                left_weight += weight
            else:
                right_weight += weight
        
        total = left_weight + right_weight
        if total == 0:
            return {'balance_score': 50, 'left_weight': 0, 'right_weight': 0, 'type': 'Unknown'}
        
        left_pct = (left_weight / total) * 100
        right_pct = (right_weight / total) * 100
        
        # Calculate balance score (100 = perfectly balanced)
        balance_score = 100 - abs(left_pct - right_pct)
        
        if balance_score >= 80:
            balance_type = 'Symmetrical'
            description = 'Evenly distributed visual weight'
        elif balance_score >= 60:
            balance_type = 'Slightly Off-Balance'
            description = 'Minor asymmetry adds interest'
        else:
            balance_type = 'Dynamic'
            description = 'Asymmetrical creates movement'
        
        return {
            'balance_score': round(balance_score, 1),
            'left_weight_pct': round(left_pct, 1),
            'right_weight_pct': round(right_pct, 1),
            'type': balance_type,
            'description': description
        }
    
    def _analyze_depth(self, image_array: np.ndarray) -> dict:
        """Analyze depth perception cues."""
        height, width = image_array.shape[:2]
        
        # Analyze blur in different zones (simulate depth)
        h_thirds = height // 3
        
        top_blur = self._estimate_blur(image_array[:h_thirds])
        mid_blur = self._estimate_blur(image_array[h_thirds:2*h_thirds])
        bottom_blur = self._estimate_blur(image_array[2*h_thirds:])
        
        # Determine depth type (top=background, bottom=foreground)
        if bottom_blur > mid_blur and mid_blur > top_blur:
            depth_type = 'Natural Perspective'
            description = 'Foreground appears sharp while the upper background is softer (shallow depth of field)'
        elif top_blur > mid_blur and mid_blur > bottom_blur:
            depth_type = 'Background Focused'
            description = 'Upper/distant region shows sharper detail than the lower foreground'
        elif abs(top_blur - bottom_blur) < 15:
            depth_type = 'Uniform Focus'
            description = 'Consistent sharpness across depth planes (wide aperture or graphic content)'
        else:
            depth_type = 'Multi-Plane Depth'
            description = 'Multiple distinct sharpness planes detected across the frame'

        return {
            'depth_type': depth_type,
            'description': description,
            'zone_sharpness': {
                'foreground': round(bottom_blur, 1),
                'midground': round(mid_blur, 1),
                'background': round(top_blur, 1)
            }
        }
    
    def _estimate_blur(self, zone: np.ndarray) -> float:
        """Estimate blur level in a zone."""
        if len(zone.shape) == 3:
            gray = cv2.cvtColor(zone, cv2.COLOR_RGB2GRAY)
        else:
            gray = zone
        return cv2.Laplacian(gray, cv2.CV_64F).var()
    
    def _determine_composition_type(self, detections: list, width: int, height: int) -> str:
        """Determine the type of composition."""
        if not detections:
            return 'Minimal'
        
        # Calculate bounding box coverage
        total_area = width * height
        covered_area = 0
        
        for det in detections:
            _, _, _, _, area = self._bbox_xyxy_to_geom(det.get('bbox', [0, 0, 0, 0]))
            covered_area += area
        
        coverage = (covered_area / total_area) * 100
        
        if coverage < 20:
            return 'Minimalist'
        elif coverage < 50:
            return 'Open'
        elif coverage < 80:
            return 'Filled'
        else:
            return 'Dense'
    
    def _generate_layout_description(self, zone_density: dict, thirds_analysis: dict) -> str:
        """Generate human-readable layout description."""
        # Find dominant zones
        sorted_zones = sorted(zone_density.items(), key=lambda x: x[1], reverse=True)
        
        desc_parts = []
        
        # Focus area
        if sorted_zones[0][0] in ['mid_center', 'center']:
            desc_parts.append("The visual focal point is centrally positioned")
        elif 'left' in sorted_zones[0][0]:
            desc_parts.append("Visual weight is concentrated on the left side")
        elif 'right' in sorted_zones[0][0]:
            desc_parts.append("Visual weight is concentrated on the right side")
        
        # Alignment
        if thirds_analysis['alignment_score'] > 50:
            desc_parts.append("with strong rule-of-thirds alignment")
        else:
            desc_parts.append("in a more organic arrangement")
        
        return '. '.join(desc_parts) if desc_parts else 'Standard composition'
    
    def _analyze_metadata(self, image_array: np.ndarray, image: Image.Image, source_format: str = None) -> dict:
        """Extract comprehensive metadata."""
        height, width = image_array.shape[:2]

        # Basic image properties
        channels = image_array.shape[2] if len(image_array.shape) == 3 else 1
        dtype = str(image_array.dtype)

        # Calculate statistics
        if len(image_array.shape) == 3:
            r_channel = image_array[:, :, 0]
            g_channel = image_array[:, :, 1]
            b_channel = image_array[:, :, 2]

            stats = {
                'mean_brightness': round(float(np.mean(image_array)), 2),
                'std_deviation': round(float(np.std(image_array)), 2),
                'channel_means': {
                    'red': round(float(np.mean(r_channel)), 2),
                    'green': round(float(np.mean(g_channel)), 2),
                    'blue': round(float(np.mean(b_channel)), 2)
                }
            }
        else:
            stats = {
                'mean_brightness': round(float(np.mean(image_array)), 2),
                'std_deviation': round(float(np.std(image_array)), 2)
            }

        # Histogram analysis
        histogram = self._calculate_histogram(image_array)

        # Quality indicators (pass histogram so dynamic range is actually read!)
        quality = self._assess_quality_metrics(image_array, stats, histogram)

        return {
            'dimensions': {'width': width, 'height': height, 'channels': channels},
            'data_type': dtype,
            'statistics': stats,
            'histogram': histogram,
            'quality_indicators': quality,
            'file_info': {
                'format': source_format or image.format or 'RGB',
                'mode': image.mode,
                'has_transparency': image.mode in ('RGBA', 'LA', 'P')
            }
        }
    
    def _calculate_histogram(self, image_array: np.ndarray) -> dict:
        """Calculate image histogram data."""
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = image_array
        
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = hist.flatten() / hist.sum()
        
        # Find key percentiles
        cumsum = np.cumsum(hist)
        return {
            'brightness_10pct': int(np.searchsorted(cumsum, 0.1)),
            'brightness_25pct': int(np.searchsorted(cumsum, 0.25)),
            'brightness_50pct': int(np.searchsorted(cumsum, 0.5)),
            'brightness_75pct': int(np.searchsorted(cumsum, 0.75)),
            'brightness_90pct': int(np.searchsorted(cumsum, 0.9)),
            'histogram_range': int(np.max(gray) - np.min(gray))
        }
    
    def _assess_quality_metrics(self, image_array: np.ndarray, stats: dict, histogram: dict = None) -> dict:
        """Assess various quality metrics."""
        # Dynamic range (read from histogram!)
        dynamic_range = (histogram or {}).get('histogram_range', stats.get('histogram_range', 0))
        
        if dynamic_range > 200:
            dr_quality = 'Excellent'
            dr_desc = 'Wide tonal range with deep blacks and bright whites'
        elif dynamic_range > 150:
            dr_quality = 'Good'
            dr_desc = 'Good tonal distribution'
        elif dynamic_range > 100:
            dr_quality = 'Moderate'
            dr_desc = 'Limited tonal range'
        else:
            dr_quality = 'Low'
            dr_desc = 'Compressed tonal range, may appear flat'
        
        # Contrast assessment
        std = stats.get('std_deviation', 0)
        if std > 60:
            contrast = 'High'
        elif std > 30:
            contrast = 'Medium'
        else:
            contrast = 'Low'
        
        return {
            'dynamic_range': {
                'value': dynamic_range,
                'quality': dr_quality,
                'description': dr_desc
            },
            'contrast': contrast,
            'overall_quality': 'Good' if std > 30 and dynamic_range > 100 else 'Moderate'
        }
    
    def _analyze_complexity(self, detections: list, ocr_text: str, color_analysis: dict) -> dict:
        """Analyze image complexity and estimate processing effort."""
        # Object complexity
        object_count = len(detections)
        unique_labels = len(set(d['label'] for d in detections))
        
        if object_count == 0:
            object_complexity = 'Minimal'
            object_effort = 1
        elif object_count <= 5:
            object_complexity = 'Low'
            object_effort = 2
        elif object_count <= 15:
            object_complexity = 'Medium'
            object_effort = 3
        elif object_count <= 30:
            object_complexity = 'High'
            object_effort = 4
        else:
            object_complexity = 'Very High'
            object_effort = 5
        
        # Text complexity
        text_complexity = 'None'
        text_effort = 0
        if ocr_text:
            text_length = len(ocr_text)
            if text_length < 50:
                text_complexity = 'Minimal'
                text_effort = 1
            elif text_length < 200:
                text_complexity = 'Low'
                text_effort = 2
            elif text_length < 500:
                text_complexity = 'Medium'
                text_effort = 3
            else:
                text_complexity = 'High'
                text_effort = 4
        
        # Color complexity
        color_count = color_analysis.get('color_count', 0)
        if color_count <= 3:
            color_complexity = 'Simple'
            color_effort = 1
        elif color_count <= 5:
            color_complexity = 'Moderate'
            color_effort = 2
        else:
            color_complexity = 'Complex'
            color_effort = 3
        
        # Calculate overall complexity score
        total_effort = object_effort + text_effort + color_effort
        max_effort = 12
        
        if total_effort <= 3:
            overall_complexity = 'Simple'
            estimated_time = 'Under 5 seconds'
        elif total_effort <= 6:
            overall_complexity = 'Moderate'
            estimated_time = '5-15 seconds'
        elif total_effort <= 9:
            overall_complexity = 'Complex'
            estimated_time = '15-30 seconds'
        else:
            overall_complexity = 'Very Complex'
            estimated_time = 'Over 30 seconds'
        
        return {
            'object_analysis': {
                'count': object_count,
                'unique_types': unique_labels,
                'complexity': object_complexity,
                'effort_estimate': object_effort
            },
            'text_analysis': {
                'length': len(ocr_text) if ocr_text else 0,
                'complexity': text_complexity,
                'effort_estimate': text_effort
            },
            'color_analysis': {
                'color_count': color_count,
                'complexity': color_complexity,
                'effort_estimate': color_effort
            },
            'overall_complexity': overall_complexity,
            'total_effort_score': total_effort,
            'max_effort_score': max_effort,
            'complexity_percentage': round((total_effort / max_effort) * 100, 1),
            'estimated_processing_time': estimated_time,
            'processing_recommendations': self._get_processing_recommendations(
                object_complexity, text_complexity, color_complexity
            )
        }
    
    def _get_processing_recommendations(self, obj_complex: str, text_complex: str, color_complex: str) -> list:
        """Generate processing recommendations based on complexity."""
        recommendations = []
        
        if obj_complex in ['High', 'Very High']:
            recommendations.append('Consider multiple detection passes for accuracy')
        if text_complex in ['Medium', 'High']:
            recommendations.append('OCR may require additional processing time')
        if color_complex == 'Complex':
            recommendations.append('Advanced color analysis recommended for detailed palette')
        
        if not recommendations:
            recommendations.append('Standard processing pipeline sufficient')
        
        return recommendations
    
    def _analyze_supplementary(self, detections: list, scene_info: dict, caption: str = '', metadata_analysis: dict = None, color_analysis: dict = None) -> dict:
        """Extract supplementary details and secondary attributes."""
        activities = scene_info.get('activities', [])
        stats = (metadata_analysis or {}).get('statistics', {})
        brightness = stats.get('mean_brightness', 128)
        color_temp = (color_analysis or {}).get('temperature', {}).get('temperature', 'Neutral')

        supplementary = {
            'object_summary': self._summarize_objects(detections),
            'action_context': self._extract_actions(activities),
            'setting_context': self._extract_setting(scene_info),
            'temporal_indicators': self._detect_temporal(scene_info, caption=caption, brightness=brightness, color_temp=color_temp),
            'environmental_factors': self._detect_environment(detections, scene_info, brightness=brightness),
            'content_warnings': self._check_content_warnings(detections, scene_info),
            'additional_observations': self._generate_observations(detections, scene_info)
        }

        return supplementary
    
    def _summarize_objects(self, detections: list) -> dict:
        """Create object summary."""
        if not detections:
            return {'summary': 'No objects detected', 'categories': []}
        
        # Group by label
        label_counts = Counter(d['label'] for d in detections)
        
        categories = []
        for label, count in label_counts.most_common(10):
            total_area = sum(
                self._bbox_xyxy_to_geom(d.get('bbox', [0, 0, 0, 0]))[4]
                for d in detections if d['label'] == label
            )
            categories.append({
                'label': label,
                'count': count,
                'total_area': round(total_area, 1)
            })
        
        return {
            'total_objects': len(detections),
            'unique_types': len(label_counts),
            'top_objects': categories[:5],
            'summary': f"{len(detections)} objects detected, {len(label_counts)} unique types"
        }
    
    def _extract_actions(self, activities: list) -> list:
        """Extract action context."""
        if not activities:
            return [{'action': 'Static', 'confidence': 0.5, 'description': 'No movement or action detected'}]
        
        return [
            {
                'action': act.get('activity_name', 'Unknown'),
                'confidence': act.get('confidence', 0),
                'description': act.get('rationale', '')
            }
            for act in activities[:3]
        ]
    
    def _extract_setting(self, scene_info: dict) -> dict:
        """Extract setting/location context."""
        scene_summary = scene_info.get('scene_summary', '')
        
        setting_indicators = {
            'indoor': ['indoor', 'inside', 'room', 'building', 'home', 'office'],
            'outdoor': ['outdoor', 'outside', 'outside', 'street', 'park', 'field'],
            'natural': ['nature', 'natural', 'forest', 'beach', 'mountain'],
            'urban': ['urban', 'city', 'town', 'street', 'building']
        }
        
        scene_lower = scene_summary.lower()
        detected_settings = []
        
        for setting, keywords in setting_indicators.items():
            if any(kw in scene_lower for kw in keywords):
                detected_settings.append(setting)
        
        return {
            'primary_setting': detected_settings[0] if detected_settings else 'Unknown',
            'all_settings': detected_settings,
            'description': scene_summary[:200] if scene_summary else 'No setting information available'
        }
    
    def _detect_temporal(self, scene_info: dict, caption: str = '', brightness: float = 128, color_temp: str = 'Neutral') -> dict:
        """Detect temporal indicators (time of day, season) from text + image cues."""
        combined = f"{scene_info.get('scene_summary', '')} {caption}".lower()

        temporal = {
            'time_of_day': 'Daytime' if brightness >= 115 else ('Dim / Low-Light' if brightness >= 60 else 'Night / Dark'),
            'season': 'Not Specified',
            'indicators': []
        }

        if any(w in combined for w in ['morning', 'sunrise', 'dawn']):
            temporal['time_of_day'] = 'Morning'
            temporal['indicators'].append('Golden hour lighting')
        elif any(w in combined for w in ['evening', 'sunset', 'dusk', 'twilight']):
            temporal['time_of_day'] = 'Evening / Dusk'
            temporal['indicators'].append('Warm, low-angle light')
        elif any(w in combined for w in ['night', 'midnight', 'neon']):
            temporal['time_of_day'] = 'Night'
            temporal['indicators'].append('Artificial or low-light ambience')
        elif any(w in combined for w in ['sunny', 'midday', 'noon', 'daylight']):
            temporal['time_of_day'] = 'Daytime'
            temporal['indicators'].append('Direct natural lighting')
        elif brightness < 65:
            temporal['indicators'].append('Low mean image luminance')
        elif brightness > 160 and color_temp == 'Warm':
            temporal['indicators'].append('Bright warm-toned illumination')
        else:
            temporal['indicators'].append('Balanced ambient illumination')

        if any(w in combined for w in ['summer', 'beach', 'tropical']):
            temporal['season'] = 'Summer'
        elif any(w in combined for w in ['winter', 'snow', 'frost', 'ice']):
            temporal['season'] = 'Winter'
        elif any(w in combined for w in ['spring', 'blossom', 'bloom']):
            temporal['season'] = 'Spring'
        elif any(w in combined for w in ['autumn', 'fall', 'harvest']):
            temporal['season'] = 'Autumn'

        return temporal

    def _detect_environment(self, detections: list, scene_info: dict, brightness: float = 128) -> dict:
        """Detect environmental factors."""
        env_factors = []
        labels = [d['label'].lower() for d in detections]

        if any(l in labels for l in ['sky', 'cloud', 'sun', 'tree', 'bird']):
            env_factors.append('Outdoor environment')
        if any(l in labels for l in ['person', 'man', 'woman']):
            env_factors.append('Human presence')
        if any(l in labels for l in ['car', 'bus', 'train', 'truck', 'motorcycle', 'bicycle']):
            env_factors.append('Transportation')
        if any(l in labels for l in ['potted plant', 'tree', 'plant', 'grass']):
            env_factors.append('Vegetation')
        if any(l in labels for l in ['laptop', 'tv', 'keyboard', 'cell phone', 'mouse']):
            env_factors.append('Technology / Devices')

        return {
            'factors': env_factors if env_factors else ['General environment'],
            'lighting_type': self._detect_lighting(scene_info, brightness=brightness)
        }

    def _detect_lighting(self, scene_info: dict, brightness: float = 128) -> str:
        """Detect lighting type using scene context and actual luminance."""
        summary = scene_info.get('scene_summary', '').lower()

        if 'digital' in summary or 'graphic' in summary:
            return 'Digital / Synthetic Rendering'
        if brightness < 65 or 'dark' in summary or 'shadow' in summary:
            return 'Low / Dramatic Lighting'
        if brightness > 165 or 'bright' in summary or 'sunny' in summary:
            return 'Bright / High-Key Lighting'
        if 'indoor' in summary:
            return 'Ambient / Indoor Lighting'
        if 'outdoor' in summary:
            return 'Natural / Outdoor Lighting'
        return 'Balanced Ambient Lighting'
    
    def _check_content_warnings(self, detections: list, scene_info: dict) -> list:
        """Check for content warnings."""
        warnings = []
        
        # Check for potentially concerning content
        concerning = ['weapon', 'gun', 'blood', 'fire', 'smoke']
        
        labels = [d['label'].lower() for d in detections]
        
        for concern in concerning:
            if concern in labels:
                warnings.append({
                    'type': 'Content Notice',
                    'message': f'Detected potentially sensitive content: {concern}',
                    'severity': 'Low'
                })
        
        return warnings
    
    def _generate_observations(self, detections: list, scene_info: dict) -> list:
        """Generate additional observations."""
        observations = []
        
        # Add observations based on detection count
        if len(detections) == 0:
            observations.append('Minimal subject matter - clean composition')
        elif len(detections) <= 3:
            observations.append('Simple composition with few elements')
        elif len(detections) <= 10:
            observations.append('Moderate complexity with several elements')
        else:
            observations.append('Complex scene with multiple elements')
        
        # Add confidence observation
        if detections:
            avg_conf = sum(d['confidence'] for d in detections) / len(detections)
            if avg_conf > 0.8:
                observations.append('High detection confidence - reliable object identification')
            elif avg_conf > 0.5:
                observations.append('Moderate detection confidence - some uncertainty')
        
        return observations
    
    def _generate_deep_description(self, caption: str, color_analysis: dict, 
                                    theme_analysis: dict, dimensional_analysis: dict,
                                    complexity_analysis: dict, scene_info: dict) -> str:
        """Generate comprehensive deep description."""
        parts = []
        
        # Opening - visual summary
        parts.append(f"This image presents a {dimensional_analysis['orientation'].lower()} "
                    f"visual with an aspect ratio of {dimensional_analysis['aspect_category']}, "
                    f"measured at {dimensional_analysis['resolution_string']} "
                    f"({dimensional_analysis['megapixels']} megapixels).")
        
        def _art(phrase: str) -> str:
            w = (phrase or '').strip().lstrip('"\'(').lower()
            return 'an' if w[:1] in ('a', 'e', 'i', 'o', 'u') else 'a'

        # Color description (deduplicate color names)
        if color_analysis.get('dominant_colors'):
            palette = color_analysis.get('palette', color_analysis['dominant_colors'])
            color_names = list(dict.fromkeys(c['name'] for c in palette[:5]))[:3]
            parts.append(f"The color palette is predominantly composed of {', '.join(color_names)}, "
                        f"creating a {color_analysis['temperature']['temperature'].lower()} "
                        f"atmospheric feel with {color_analysis['harmony']['type'].lower()} color harmony.")
        
        # Theme description
        if theme_analysis.get('primary_theme'):
            theme_name = theme_analysis['primary_theme']
            parts.append(f"The content depicts {_art(theme_name)} {theme_name} scene — "
                        f"{theme_analysis['primary_description']}.")
        
        # Composition / Style (avoid awkward "poster photography" / "photography photography")
        if theme_analysis.get('style'):
            style = theme_analysis['style']['primary_style'].strip()
            parts.append(f"Stylistically, this reflects {_art(style)} {style.lower()} presentation.")
        
        # Complexity (fix key name: 'count', not 'total_objects'!)
        complexity = complexity_analysis.get('overall_complexity', 'Unknown')
        obj_count = complexity_analysis.get('object_analysis', {}).get('count', 0)
        text_len = complexity_analysis.get('text_analysis', {}).get('length', 0)
        parts.append(f"From a technical perspective, the image presents {complexity.lower()} complexity "
                    f"with {obj_count} detected object{'s' if obj_count != 1 else ''} "
                    f"and {text_len} character{'s' if text_len != 1 else ''} of extracted text.")
        
        # Quality notes
        metadata = dimensional_analysis
        if metadata.get('resolution_category'):
            print_300 = metadata.get('print_size_inches', {}).get('at_300dpi', 'standard printing')
            parts.append(f"At {metadata['resolution_category']} resolution ({metadata.get('megapixels', 0)} MP), "
                        f"it is suitable for digital viewing and prints up to {print_300} at 300 DPI.")
        
        # Final summary from scene info
        scene_summary = scene_info.get('scene_summary', '')
        if scene_summary:
            clean_summary = re.sub(r'\s+', ' ', re.sub(r'[^\w\s\.,/\-"]', '', scene_summary)).strip()
            if len(clean_summary) > 180:
                clean_summary = clean_summary[:180].rstrip() + '...'
            if clean_summary:
                parts.append(clean_summary if clean_summary.endswith('.') else clean_summary + '.')
        
        return ' '.join(parts)
