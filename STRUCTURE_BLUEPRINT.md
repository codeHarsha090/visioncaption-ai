# VisionCaption AI - Complete Project Structure Blueprint

## Table of Contents
1. [Project Overview](#project-overview)
2. [Directory Structure](#directory-structure)
3. [All Project Files](#all-project-files)
4. [Component Relationships](#component-relationships)
5. [Technology Stack](#technology-stack)
6. [Features & Modules](#features--modules)
7. [Data Models](#data-models)
8. [API Endpoints](#api-endpoints)
9. [Deployment](#deployment)

---

## 1. Project Overview

**Project Name:** VisionCaption AI  
**Type:** Django Web Application with AI/ML  
**Core Functionality:** Image upload and AI-powered caption generation with object detection, OCR, scene understanding, and advanced analysis

---

## 2. Directory Structure

```
aicaptionimage/
├── apps/                          # Django applications
│   ├── captioning/               # Main captioning app
│   │   ├── ai/                  # AI modules
│   │   ├── services/            # Business logic services
│   │   ├── migrations/          # Database migrations
│   │   ├── templatetags/        # Custom template tags
│   │   ├── __init__.py
│   │   ├── admin.py            # Django admin configuration
│   │   ├── apps.py             # App configuration
│   │   ├── forms.py            # Form classes
│   │   ├── models.py           # Database models
│   │   ├── urls.py             # URL routing
│   │   └── views.py            # View handlers
│   ├── accounts/               # User authentication app
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── models.py           # Custom user model
│   │   └── urls.py
│   └── analytics/               # Analytics app
│       ├── __init__.py
│       └── urls.py
├── config/                      # Django configuration
│   ├── __init__.py
│   ├── asgi.py                 # ASGI entry point
│   ├── settings.py             # Django settings
│   ├── urls.py                 # Root URL config
│   └── wsgi.py                 # WSGI entry point
├── templates/                   # HTML templates
│   ├── base.html              # Base template
│   ├── dashboard.html         # Dashboard page
│   ├── history.html           # History page
│   ├── references.html         # References page
│   ├── result.html            # Result display page
│   └── upload.html             # Upload page
├── static/                     # Static files
│   ├── css/                   # CSS stylesheets
│   │   ├── advanced_result.css
│   │   ├── dashboard.css
│   │   ├── history.css
│   │   ├── result.css
│   │   ├── theme.css
│   │   └── upload.css
│   └── js/                    # JavaScript files
│       ├── main.js
│       └── upload.js
├── media/                       # User uploaded files
│   └── uploads/
│       └── 2026/
│           └── 03/
│               └── 30/
├── src/                         # Frontend source (Vite/TypeScript)
│   ├── App.tsx
│   ├── index.css
│   ├── main.tsx
│   └── utils/
│       └── cn.ts
├── config/                      # Build configuration
├── manage.py                    # Django management script
├── requirements.txt             # Python dependencies
├── package.json                 # Node.js dependencies
├── package-lock.json
├── tsconfig.json                # TypeScript configuration
├── vite.config.ts               # Vite configuration
├── db.sqlite3                   # SQLite database
├── create_admin.py             # Admin creation script
├── yolov8n.pt                  # YOLO model weights
└── PROJECT_BLUEPRINT.md         # This blueprint
```

---

## 3. All Project Files

### 3.1 Core Application Files

| File Path | Purpose | Lines |
|-----------|---------|-------|
| `manage.py` | Django management CLI | 682 |
| `requirements.txt` | Python dependencies | 582 |

### 3.2 Configuration

| File Path | Purpose |
|-----------|---------|
| `config/__init__.py` | Package init |
| `config/settings.py` | Django settings (AI config, database, apps) |
| `config/urls.py` | Root URL configuration |
| `config/wsgi.py` | WSGI application |
| `config/asgi.py` | ASGI application |

### 3.3 Captioning App - Main

| File Path | Purpose |
|-----------|---------|
| `apps/captioning/__init__.py` | Package init |
| `apps/captioning/apps.py` | App configuration |
| `apps/captioning/models.py` | Database models (570+ lines) |
| `apps/captioning/views.py` | View handlers (483+ lines) |
| `apps/captioning/urls.py` | URL routing |
| `apps/captioning/forms.py` | Form validation |
| `apps/captioning/admin.py` | Admin interface |

### 3.4 Captioning App - AI Modules

| File Path | Purpose |
|-----------|---------|
| `apps/captioning/ai/__init__.py` | Package init |
| `apps/captioning/ai/caption_model.py` | BLIP caption generation |
| `apps/captioning/ai/object_detector.py` | YOLO object detection |
| `apps/captioning/ai/ocr_reader.py` | EasyOCR text extraction |
| `apps/captioning/ai/scene_understanding.py` | Scene analysis |

### 3.5 Captioning App - Services

| File Path | Purpose |
|-----------|---------|
| `apps/captioning/services/__init__.py` | Package init |
| `apps/captioning/services/inference_service.py` | Main pipeline orchestration |
| `apps/captioning/services/advanced_analysis_service.py` | Deep analysis (57K+ lines) |
| `apps/captioning/services/post_processor.py` | Caption post-processing |
| `apps/captioning/services/export_service.py` | JSON/PDF export |
| `apps/captioning/services/citation_service.py` | Reference generation |

### 3.6 Captioning App - Template Tags

| File Path | Purpose |
|-----------|---------|
| `apps/captioning/templatetags/__init__.py` | Package init |
| `apps/captioning/templatetags/custom_filters.py` | Custom template filters |

### 3.7 Accounts App

| File Path | Purpose |
|-----------|---------|
| `apps/accounts/__init__.py` | Package init |
| `apps/accounts/models.py` | Custom user model |
| `apps/accounts/urls.py` | Authentication URLs |
| `apps/accounts/migrations/__init__.py` | Migrations init |
| `apps/accounts/migrations/0001_initial.py` | Initial migration |

### 3.8 Analytics App

| File Path | Purpose |
|-----------|---------|
| `apps/analytics/__init__.py` | Package init |
| `apps/analytics/urls.py` | Analytics URLs |

### 3.9 Templates

| File Path | Purpose |
|-----------|---------|
| `templates/base.html` | Base layout template |
| `templates/dashboard.html` | Main dashboard |
| `templates/upload.html` | Image upload page |
| `templates/result.html` | Analysis results (58K+ chars) |
| `templates/history.html` | History with pagination |
| `templates/references.html` | Model references |

### 3.10 Static Files - CSS

| File Path | Purpose |
|-----------|---------|
| `static/css/theme.css` | Main theme styles |
| `static/css/dashboard.css` | Dashboard styles |
| `static/css/upload.css` | Upload page styles |
| `static/css/result.css` | Result display styles |
| `static/css/history.css` | History page styles |
| `static/css/advanced_result.css` | Advanced result styles |

### 3.11 Static Files - JavaScript

| File Path | Purpose |
|-----------|---------|
| `static/js/main.js` | Main JavaScript |
| `static/js/upload.js` | Upload handling |

### 3.12 Build Configuration

| File Path | Purpose |
|-----------|---------|
| `package.json` | Node.js dependencies |
| `package-lock.json` | Locked dependencies |
| `tsconfig.json` | TypeScript config |
| `vite.config.ts` | Vite build config |
| `src/App.tsx` | React main component |
| `src/main.tsx` | React entry point |
| `src/index.css` | React CSS |
| `src/utils/cn.ts` | Utility function |

---

## 4. Component Relationships

### 4.1 Request Flow

```
User Request
      │
      ▼
config/urls.py (Root Router)
      │
      ├── admin/ → Django Admin
      ├── accounts/ → apps.accounts.urls → Login/Logout/Register
      ├── analytics/ → apps.analytics.urls → Analytics
      └── / → apps.captioning.urls
                  │
                  ├── / → dashboard() → dashboard.html
                  ├── /upload/ → upload_view() → upload.html
                  ├── /result/<uuid>/ → result_view() → result.html
                  ├── /history/ → history_view() → history.html
                  ├── /references/<uuid>/ → references_view()
                  ├── /api/analyze/<uuid>/ → api_analyze() → JSON
                  ├── /api/feedback/<uuid>/ → api_feedback()
                  ├── /export/<uuid>/json/ → export_json()
                  ├── /export/<uuid>/pdf/ → export_pdf()
                  ├── /ajax/upload/ → ajax_upload()
                  ├── /delete/<uuid>/ → delete_upload()
                  └── /restore/<uuid>/ → restore_upload()
```

### 4.2 Service Dependencies

```
InferenceService (services/inference_service.py)
      │
      ├── CaptionGenerator (ai/caption_model.py)
      │     └── transformers.BlipForConditionalGeneration
      │
      ├── ObjectDetector (ai/object_detector.py)
      │     └── ultralytics.YOLO
      │
      ├── OCRReader (ai/ocr_reader.py)
      │     └── easyocr.Reader
      │
      ├── SceneUnderstanding (ai/scene_understanding.py)
      │
      ├── AdvancedAnalysisService (services/advanced_analysis_service.py)
      │     ├── opencv-python
      │     ├── scikit-learn
      │     └── numpy
      │
      ├── PostProcessor (services/post_processor.py)
      │
      └── CitationService (services/citation_service.py)
```

### 4.3 Data Model Relationships

```
User (apps.accounts.models.User)
    │
    └── (1:N) UploadImage (uploaded_by)
                  │
                  └── (1:1) AnalysisResult
                              │
                              ├── (N) DetectedObject
                              ├── (N) SpatialRelation
                              ├── (N) ActivityTag
                              ├── (N) ReferenceLink
                              ├── (N) UserFeedback
                              ├── (N) ColorPaletteEntry
                              └── (N) LayoutZone
```

---

## 5. Technology Stack

### 5.1 Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Django | >=5.1, <6.0 | Web framework |
| Django REST Framework | >=3.14, <4.0 | REST API |
| Python | 3.10+ | Runtime |

### 5.2 AI/ML

| Library | Version | Purpose |
|---------|---------|---------|
| torch | >=2.1, <3.0 | Deep learning |
| torchvision | >=0.16, <1.0 | Vision utilities |
| transformers | >=4.35, <5.0 | BLIP model |
| ultralytics | >=8.0, <9.0 | YOLO detection |
| easyocr | >=1.7, <2.0 | OCR engine |
| pytesseract | >=0.3, <1.0 | OCR fallback |

### 5.3 Image Processing

| Library | Version | Purpose |
|---------|---------|---------|
| Pillow | >=10.0, <11.0 | Image handling |
| opencv-python | >=4.8, <5.0 | Computer vision |
| numpy | >=1.24, <2.0 | Numerical |
| scikit-learn | >=1.3, <2.0 | ML utilities |
| scikit-image | >=0.22, <1.0 | Image processing |

### 5.4 Other

| Library | Version | Purpose |
|---------|---------|---------|
| reportlab | >=4.0, <5.0 | PDF export |
| python-magic | >=0.4, <1.0 | File type detection |

### 5.5 Frontend

| Technology | Purpose |
|------------|---------|
| HTML5 | Markup |
| CSS3 | Styling |
| JavaScript | Interactivity |
| Vite | Build tool |
| TypeScript | Type safety |

---

## 6. Features & Modules

### 6.1 Core Features

| Feature | Module | Status |
|---------|--------|--------|
| Image Upload | views.upload_view() | Complete |
| Caption Generation | ai/caption_model.py (BLIP) | Complete |
| Object Detection | ai/object_detector.py (YOLO) | Disabled |
| OCR | ai/ocr_reader.py (EasyOCR) | Disabled |
| Scene Understanding | ai/scene_understanding.py | Complete |
| Advanced Analysis | services/advanced_analysis_service.py | Complete |
| Export JSON | views.export_json() | Complete |
| Export PDF | views.export_pdf() | Complete |
| History | views.history_view() | Complete |
| User Feedback | views.api_feedback() | Complete |

### 6.2 Database Models

| Model | Fields | Purpose |
|-------|--------|---------|
| UploadImage | image, original_name, file_size, dimensions, status | Image storage |
| AnalysisResult | caption, scene_summary, confidence, colors, metadata | Main results |
| DetectedObject | label, confidence, bbox | Object detection |
| SpatialRelation | subject, relation, object_name | Object relationships |
| ActivityTag | activity_name, confidence, rationale | Activity recognition |
| ReferenceLink | title, url, source_type | Citations |
| UserFeedback | rating, comment, corrected_caption | User input |
| ColorPaletteEntry | hex_code, rgb, frequency | Color analysis |
| LayoutZone | zone_type, coordinates | Composition analysis |

### 6.3 Views

| View Function | Template | Purpose |
|---------------|----------|---------|
| dashboard() | dashboard.html | Main page |
| upload_view() | upload.html | Image upload |
| result_view() | result.html | Display results |
| history_view() | history.html | History list |
| references_view() | references.html | Citations |
| api_analyze() | JSON | API endpoint |
| api_feedback() | JSON | Feedback API |
| export_json() | JSON file | JSON export |
| export_pdf() | PDF file | PDF export |
| ajax_upload() | JSON | AJAX upload |
| delete_upload() | Redirect | Soft delete |
| restore_upload() | Redirect | Restore |

---

## 7. Data Models

### 7.1 UploadImage Model

```python
class UploadImage(models.Model):
    id = models.UUIDField(primary_key=True)
    image = models.ImageField(upload_to='uploads/%Y/%m/%d/')
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField()
    uploaded_by = models.ForeignKey(User, on_delete=SET_NULL)
    file_size = models.BigIntegerField()
    mime_type = models.CharField(max_length=100)
    width = models.IntegerField()
    height = models.IntegerField()
    status = models.CharField(choices=STATUS_CHOICES)
    is_deleted = models.BooleanField()
    deleted_at = models.DateTimeField(null=True)
    error_message = models.TextField()
```

### 7.2 AnalysisResult Model

```python
class AnalysisResult(models.Model):
    id = models.UUIDField(primary_key=True)
    upload = models.OneToOneField(UploadImage)
    
    # Captions
    caption = models.TextField()
    short_caption = models.CharField(max_length=255)
    detailed_caption = models.TextField()
    
    # Scene
    scene_summary = models.TextField()
    scene_type = models.CharField(max_length=100)
    
    # Metrics
    clarity_score = models.FloatField()
    clarity_label = models.CharField()
    confidence_score = models.FloatField()
    
    # OCR
    ocr_text = models.TextField()
    
    # Counts
    object_count = models.IntegerField()
    
    # JSON Fields
    theme_analysis = models.JSONField()
    dimensional_analysis = models.JSONField()
    structural_analysis = models.JSONField()
    color_analysis = models.JSONField()
    complexity_analysis = models.JSONField()
    
    # Color
    color_harmony = models.CharField(max_length=50)
    color_temperature = models.CharField(max_length=20)
    
    # Style
    primary_theme = models.CharField(max_length=50)
    mood = models.CharField(max_length=50)
    visual_style = models.CharField(max_length=50)
    
    # Composition
    complexity_score = models.FloatField()
    composition_type = models.CharField(max_length=30)
    visual_balance = models.CharField(max_length=30)
    thirds_alignment_score = models.IntegerField()
    
    # Processing
    processing_time = models.FloatField()
    created_at = models.DateTimeField()
```

---

## 8. API Endpoints

### 8.1 Analysis API

**GET** `/api/analyze/<uuid:id>/`

Response:
```json
{
  "upload_id": "uuid",
  "caption": "Generated caption",
  "scene_summary": "Scene description",
  "clarity": {
    "resolution": "1920x1080",
    "quality_label": "high",
    "reliability_note": "Note"
  },
  "objects": [{"label": "person", "confidence": 0.98}],
  "activities": [{"activity_name": "working", "confidence": 0.92}],
  "spatial_relations": [],
  "ocr_text": "",
  "confidence_score": 0.85,
  "processing_time": 8.5,
  "references": [{"title": "BLIP", "url": "url", "source_type": "model"}]
}
```

### 8.2 Feedback API

**POST** `/api/feedback/<uuid:id>/`

Request:
```json
{
  "rating": 4,
  "comment": "Good result",
  "corrected_caption": "Optional correction"
}
```

Response:
```json
{
  "success": true,
  "message": "Feedback submitted successfully!"
}
```

### 8.3 Export Endpoints

| Endpoint | Method | Returns |
|----------|--------|---------|
| `/export/<uuid>/json/` | GET | Downloadable JSON |
| `/export/<uuid>/pdf/` | GET | Downloadable PDF |

---

## 9. Deployment

### 9.1 Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run server
python manage.py runserver
```

### 9.2 Production (Recommended)

| Component | Technology |
|-----------|------------|
| Web Server | Nginx |
| App Server | Gunicorn |
| Database | PostgreSQL |
| Cache | Redis |
| Container | Docker |

### 9.3 Docker

```dockerfile
FROM python:3.10-slim
RUN apt-get update && apt-get install -y libpq-dev build-essential libgl1-mesa-glx
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
```

---

## Summary

This blueprint documents the complete project structure including:

- **75+ files** across apps, config, templates, and static assets
- **4 Django apps**: captioning, accounts, analytics
- **4 AI modules**: caption, detection, OCR, scene understanding
- **5 services**: inference, advanced analysis, post-processor, export, citation
- **9 database models** for complete data storage
- **12+ view functions** for full functionality
- **Full technology stack** from Django to AI/ML libraries

**Document Version:** 2.0  
**Last Updated:** 2026-03-30
