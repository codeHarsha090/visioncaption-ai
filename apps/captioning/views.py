"""
Django views for the VisionCaption AI application.
"""

import logging
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import close_old_connections, models
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import UploadImage, AnalysisResult, UserFeedback
from .forms import UploadImageForm, UserFeedbackForm
from .services.export_service import ExportService
from .services.inference_service import get_progress, is_active, set_progress

logger = logging.getLogger(__name__)
analysis_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='image-analysis')
_warmup_started = False
_warmup_lock = threading.Lock()


def _maybe_warmup_models():
    """Start loading BLIP in the background only when Gemini Vision isn't configured."""
    global _warmup_started
    if 'test' in sys.argv:
        return
    try:
        from .ai.vision_llm import get_gemini_api_key
        if get_gemini_api_key():
            return
    except Exception:
        pass
    with _warmup_lock:
        if _warmup_started:
            return
        _warmup_started = True

    def _warmup():
        try:
            from .ai.caption_model import CaptionGenerator
            CaptionGenerator(lazy=True).ensure_loaded()
        except Exception as exc:
            logger.warning("Background model warmup skipped: %s", exc)

    t = threading.Thread(target=_warmup, name='blip-warmup', daemon=True)
    t.start()


def _run_analysis(upload_id):
    """Run model inference outside the request thread."""
    close_old_connections()
    try:
        from .services.inference_service import InferenceService
        InferenceService().run_analysis(upload_id)
    except Exception as error:
        logger.exception("Image analysis failed for upload %s", upload_id)
        UploadImage.objects.filter(id=upload_id).update(
            status='failed',
            error_message=str(error),
        )
        set_progress(upload_id, 'failed', str(error), 0)
    finally:
        close_old_connections()


def _queue_analysis(upload):
    set_progress(upload.id, 'pending', 'Queued for AI analysis...', 5)
    try:
        analysis_executor.submit(_run_analysis, str(upload.id))
    except RuntimeError as error:
        upload.status = 'failed'
        upload.error_message = str(error)
        upload.save(update_fields=['status', 'error_message'])
        set_progress(upload.id, 'failed', str(error), 0)
        raise


def _create_upload(form, user=None):
    image_file = form.cleaned_data['image']
    upload = UploadImage.objects.create(
        image=image_file,
        original_name=image_file.name,
        file_size=image_file.size,
        mime_type=form.cleaned_data['mime_type'],
        width=form.cleaned_data['width'],
        height=form.cleaned_data['height'],
        uploaded_by=user if (user and user.is_authenticated) else None,
        status='pending',
    )
    _queue_analysis(upload)
    return upload


def _get_user_upload(request, id, include_deleted=False):
    """Fetch an upload strictly owned by request.user (or any if staff/superuser)."""
    qs = UploadImage.objects.all() if include_deleted else UploadImage.objects.filter(is_deleted=False)
    if request.user.is_superuser:
        return get_object_or_404(qs, id=id)
    return get_object_or_404(qs, id=id, uploaded_by=request.user)


def dashboard(request):
    """Display the dashboard with strictly personal analyses for logged-in users."""
    if request.user.is_authenticated:
        base_qs = UploadImage.objects.filter(uploaded_by=request.user, is_deleted=False)
        recent_uploads = (
            base_qs.filter(status='completed')
            .select_related('analysis')[:6]
        )
        recent_analyses = []
        for upload in recent_uploads:
            try:
                analysis = upload.analysis
                recent_analyses.append({
                    'upload': upload,
                    'analysis': analysis,
                    'caption': analysis.caption[:110] + '...' if len(analysis.caption) > 110 else analysis.caption,
                })
            except AnalysisResult.DoesNotExist:
                pass

        total_uploads = base_qs.count()
        completed_analyses = base_qs.filter(status='completed').count()
        avg_confidence = 0.0
        if completed_analyses > 0:
            agg = AnalysisResult.objects.filter(
                upload__uploaded_by=request.user,
                upload__status='completed',
                upload__is_deleted=False,
            ).aggregate(avg=models.Avg('confidence_score'))
            avg_confidence = float(agg.get('avg') or 0.0)
    else:
        recent_analyses = []
        total_uploads = 0
        completed_analyses = 0
        avg_confidence = 0.0

    context = {
        'recent_analyses': recent_analyses,
        'stats': {
            'total_uploads': total_uploads,
            'completed': completed_analyses,
            'avg_confidence': avg_confidence,
        },
        'form': UploadImageForm(),
    }
    return render(request, 'dashboard.html', context)


def _get_engine_status():
    """Return lightweight status of active AI engines without loading heavy weights."""
    from .ai.vision_llm import get_gemini_api_key
    from .ai.object_detector import ObjectDetector
    from .ai.ocr_reader import _find_tesseract_cmd, _has_complete_easyocr_models

    gemini_ready = bool(get_gemini_api_key())
    yolo_ready = ObjectDetector(lazy=True)._find_local_yolo() is not None
    ocr_ready = bool(_find_tesseract_cmd() or _has_complete_easyocr_models())
    return {
        'gemini_ready': gemini_ready,
        'yolo_ready': yolo_ready,
        'ocr_ready': ocr_ready,
        'engine_label': (
            'Gemini Vision API (Fast)' + (' + YOLOv8n' if yolo_ready else '')
            if gemini_ready
            else f"Local BLIP + {'YOLOv8n' if yolo_ready else 'DETR'}" + (' + OCR' if ocr_ready else '')
        ),
    }


@login_required
def upload_view(request):
    """Display the upload page and handle standard form uploads."""
    _maybe_warmup_models()
    engine_status = _get_engine_status()

    if request.method == 'POST':
        form = UploadImageForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                upload = _create_upload(form, user=request.user)
                return render(request, 'upload.html', {
                    'form': UploadImageForm(),
                    'upload_id': str(upload.id),
                    'status_url': reverse(
                        'captioning:analysis_status',
                        kwargs={'id': str(upload.id)},
                    ),
                    'engine_status': engine_status,
                })
            except RuntimeError:
                logger.exception("Could not queue image analysis")
                messages.error(request, "The analysis service is unavailable. Please try again.")
        else:
            for _, errors in form.errors.items():
                for error in errors:
                    messages.error(request, str(error))
    else:
        form = UploadImageForm()

    return render(request, 'upload.html', {'form': form, 'engine_status': engine_status})


@login_required
@require_http_methods(["GET"])
def result_view(request, id):
    """Display the full analysis result page (strictly owner-only)."""
    upload = _get_user_upload(request, id, include_deleted=True)

    try:
        analysis = upload.analysis
    except AnalysisResult.DoesNotExist:
        analysis = None

    if analysis is None or upload.status != 'completed':
        if upload.status == 'failed':
            messages.error(request, f"Analysis failed: {upload.error_message or 'Please retry.'}")
        else:
            messages.info(request, "This image is still processing or waiting to be analyzed.")
        return redirect('captioning:upload')

    detected_objects = list(analysis.detected_objects.all())
    objects_payload = [
        {
            'label': obj.label,
            'confidence': round(obj.confidence * 100, 1),
            'bbox': [obj.bbox_x, obj.bbox_y, obj.bbox_w, obj.bbox_h],
        }
        for obj in detected_objects
    ]
    existing_feedback = list(analysis.feedback.all()[:5])

    context = {
        'upload': upload,
        'analysis': analysis,
        'detected_objects': detected_objects,
        'objects_payload': objects_payload,
        'spatial_relations': analysis.spatial_relations.all(),
        'activities': analysis.activities.all(),
        'references': analysis.references.all(),
        'color_palette': analysis.color_palette.all(),
        'layout_zones': analysis.layout_zones.all(),
        'feedback_form': UserFeedbackForm(),
        'existing_feedback': existing_feedback,
    }
    return render(request, 'result.html', context)


@login_required
@require_http_methods(["GET"])
def history_view(request):
    """Display strictly the logged-in user's analysis history with filters."""
    search_query = request.GET.get('q', '').strip()
    date_filter = request.GET.get('date', '').strip()
    status_filter = request.GET.get('status', '').strip()

    uploads = UploadImage.objects.filter(uploaded_by=request.user, is_deleted=False).select_related('analysis')

    if status_filter:
        uploads = uploads.filter(status=status_filter)

    if search_query:
        uploads = uploads.filter(original_name__icontains=search_query)

    now = timezone.now()
    if date_filter == 'today':
        uploads = uploads.filter(uploaded_at__date=now.date())
    elif date_filter == 'week':
        uploads = uploads.filter(uploaded_at__gte=now - timedelta(days=7))
    elif date_filter == 'month':
        uploads = uploads.filter(uploaded_at__gte=now - timedelta(days=30))

    paginator = Paginator(uploads, 12)
    page = request.GET.get('page', 1)
    try:
        uploads_page = paginator.page(page)
    except PageNotAnInteger:
        uploads_page = paginator.page(1)
    except EmptyPage:
        uploads_page = paginator.page(paginator.num_pages)

    history_items = []
    for upload in uploads_page:
        try:
            analysis = upload.analysis
            caption_preview = analysis.caption[:90] + '...' if len(analysis.caption) > 90 else analysis.caption
        except AnalysisResult.DoesNotExist:
            analysis = None
            caption_preview = (
                f"Failed: {upload.error_message[:80]}" if upload.status == 'failed' and upload.error_message
                else ("Still processing — click Retry to restart." if upload.status in ('processing', 'pending') else "No analysis yet.")
            )
        history_items.append({
            'upload': upload,
            'analysis': analysis,
            'caption': caption_preview,
            'is_stuck': upload.status in ('processing', 'pending') and not is_active(upload.id) and get_progress(upload.id) is None,
        })

    context = {
        'history_items': history_items,
        'paginator': uploads_page,
        'search_query': search_query,
        'date_filter': date_filter,
        'status_filter': status_filter,
    }
    return render(request, 'history.html', context)


@login_required
@require_http_methods(["GET"])
def references_view(request, id):
    """Display references page for an owned analysis."""
    upload = _get_user_upload(request, id, include_deleted=True)
    analysis = get_object_or_404(AnalysisResult, upload=upload)
    references = analysis.references.all()

    return render(request, 'references.html', {
        'upload': upload,
        'analysis': analysis,
        'references': references,
    })


@login_required
@require_http_methods(["POST"])
def delete_upload(request, id):
    """Soft delete an uploaded image owned by the user."""
    upload = _get_user_upload(request, id, include_deleted=True)
    upload.is_deleted = True
    upload.deleted_at = timezone.now()
    upload.save(update_fields=['is_deleted', 'deleted_at'])

    messages.success(request, f'"{upload.original_name}" has been deleted.')
    return redirect('captioning:history')


@login_required
@require_http_methods(["POST"])
def restore_upload(request, id):
    """Restore a soft-deleted uploaded image owned by the user."""
    qs = UploadImage.objects.filter(is_deleted=True)
    if not request.user.is_superuser:
        qs = qs.filter(uploaded_by=request.user)
    upload = get_object_or_404(qs, id=id)
    upload.is_deleted = False
    upload.deleted_at = None
    upload.save(update_fields=['is_deleted', 'deleted_at'])

    messages.success(request, f'"{upload.original_name}" has been restored.')
    return redirect('captioning:history')


@login_required
@require_http_methods(["POST"])
def reanalyze_upload(request, id):
    """Re-queue an owned upload for fresh AI analysis."""
    upload = _get_user_upload(request, id, include_deleted=False)
    upload.status = 'pending'
    upload.error_message = ''
    upload.save(update_fields=['status', 'error_message'])
    try:
        _queue_analysis(upload)
    except RuntimeError:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'Analysis service unavailable.'}, status=503)
        messages.error(request, 'The analysis service is unavailable. Please try again.')
        return redirect('captioning:history')

    status_url = reverse('captioning:analysis_status', kwargs={'id': str(upload.id)})
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'upload_id': str(upload.id),
            'status': 'pending',
            'status_url': status_url,
        }, status=202)

    return render(request, 'upload.html', {
        'form': UploadImageForm(),
        'upload_id': str(upload.id),
        'status_url': status_url,
    })


@login_required
@require_http_methods(["GET"])
def api_analyze(request, id):
    """Return full JSON API for an owned analysis result."""
    upload = _get_user_upload(request, id, include_deleted=True)
    analysis = get_object_or_404(AnalysisResult, upload=upload)
    data = ExportService().export_json(analysis)
    return JsonResponse(data)


@login_required
@require_http_methods(["GET"])
def analysis_status(request, id):
    """Return the processing status and live stage progress for an owned image."""
    upload = _get_user_upload(request, id, include_deleted=True)
    data = {'status': upload.status}

    if upload.status == 'completed':
        data['result_url'] = reverse(
            'captioning:result',
            kwargs={'id': str(upload.id)},
        )
    elif upload.status == 'failed':
        data['error'] = upload.error_message or 'Analysis failed. Please try again.'
        data['retry_url'] = reverse('captioning:reanalyze', kwargs={'id': str(upload.id)})
    else:
        prog = get_progress(upload.id)
        if prog:
            data['stage'] = prog['stage']
            data['message'] = prog['message']
            data['progress'] = prog['percent']
        elif not is_active(upload.id):
            data['stale'] = True
            data['message'] = 'This job was interrupted (server restarted). Click Retry to run it again.'
            data['retry_url'] = reverse('captioning:reanalyze', kwargs={'id': str(upload.id)})

    return JsonResponse(data)


@login_required
@require_http_methods(["POST"])
def api_feedback(request, id):
    """Submit user feedback for an owned analysis."""
    upload = _get_user_upload(request, id, include_deleted=True)
    analysis = get_object_or_404(AnalysisResult, upload=upload)

    form = UserFeedbackForm(request.POST)
    if form.is_valid():
        fb = UserFeedback.objects.create(
            analysis=analysis,
            rating=form.cleaned_data['rating'],
            comment=form.cleaned_data.get('comment', ''),
            corrected_caption=form.cleaned_data.get('corrected_caption', ''),
        )
        return JsonResponse({
            'success': True,
            'message': 'Feedback submitted successfully!',
            'feedback': {
                'rating': fb.rating,
                'comment': fb.comment,
                'corrected_caption': fb.corrected_caption,
                'submitted_at': fb.submitted_at.strftime('%b %d, %Y %H:%M'),
            },
        })

    return JsonResponse({'success': False, 'errors': form.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def export_json(request, id):
    """Export an owned analysis as downloadable JSON."""
    upload = _get_user_upload(request, id, include_deleted=True)
    analysis = get_object_or_404(AnalysisResult, upload=upload)
    json_data = ExportService().export_json(analysis)
    response = JsonResponse(json_data, json_dumps_params={'indent': 2})
    response['Content-Disposition'] = f'attachment; filename="analysis_{id}.json"'
    return response


@login_required
@require_http_methods(["GET"])
def export_pdf(request, id):
    """Export an owned analysis as downloadable PDF."""
    upload = _get_user_upload(request, id, include_deleted=True)
    analysis = get_object_or_404(AnalysisResult, upload=upload)
    pdf_content = ExportService().export_pdf(analysis)
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="analysis_{id}.pdf"'
    return response


@require_http_methods(["POST"])
def ajax_upload(request):
    """Handle AJAX image upload and queue background analysis (authenticated only)."""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'error': 'Please log in or create an account to analyze images.',
            'login_url': reverse('accounts:login'),
        }, status=401)

    form = UploadImageForm(request.POST, request.FILES)

    if form.is_valid():
        try:
            upload = _create_upload(form, user=request.user)
        except RuntimeError:
            logger.exception("Could not queue image analysis")
            return JsonResponse({
                'success': False,
                'error': 'The analysis service is unavailable. Please try again.',
            }, status=503)

        return JsonResponse({
            'success': True,
            'upload_id': str(upload.id),
            'status': upload.status,
            'status_url': reverse(
                'captioning:analysis_status',
                kwargs={'id': str(upload.id)},
            ),
        }, status=202)

    return JsonResponse({
        'success': False,
        'errors': form.errors.get_json_data(),
    }, status=400)


@require_http_methods(["GET"])
def service_worker(request):
    """Serve the PWA Service Worker from root scope (/)."""
    sw_path = settings.BASE_DIR / 'static' / 'js' / 'sw.js'
    if not sw_path.is_file():
        return HttpResponse('// sw not found', content_type='application/javascript', status=404)
    response = HttpResponse(sw_path.read_text(encoding='utf-8'), content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache'
    return response


@require_http_methods(["GET"])
def offline_view(request):
    """Render offline fallback page for PWA."""
    return render(request, 'offline.html')


@require_http_methods(["GET"])
def health_check(request):
    """Lightweight health check endpoint for cloud hosting (Render/Railway/Docker)."""
    db_engine = settings.DATABASES['default'].get('ENGINE', '')
    db_type = 'postgresql' if 'postgres' in db_engine else 'sqlite'
    return JsonResponse({
        'status': 'ok',
        'database': db_type,
        'engine': _get_engine_status(),
    })
