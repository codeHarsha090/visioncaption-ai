import io
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .ai.caption_model import clean_caption_text
from .models import AnalysisResult, DetectedObject, UploadImage
from .services.citation_service import CitationService
from .services.post_processor import PostProcessor

User = get_user_model()


class UploadAnalysisQueueTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        settings_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        self.user = User.objects.create_user(
            username='alice', email='alice@example.com', password='StrongPassword123!'
        )
        self.other_user = User.objects.create_user(
            username='bob', email='bob@example.com', password='StrongPassword456!'
        )
        self.client.force_login(self.user)

    def _image_file(self):
        image_buffer = io.BytesIO()
        Image.new('RGB', (32, 32), color='blue').save(image_buffer, format='PNG')
        return SimpleUploadedFile(
            'sample.png',
            image_buffer.getvalue(),
            content_type='image/png'
        )

    def test_ajax_upload_queues_analysis_and_returns_status_url(self):
        with patch('apps.captioning.views.analysis_executor.submit') as submit:
            response = self.client.post(
                reverse('captioning:ajax_upload'),
                {'image': self._image_file()}
            )

        self.assertEqual(response.status_code, 202)
        result = response.json()
        upload = UploadImage.objects.get(id=result['upload_id'])
        self.assertEqual(upload.uploaded_by, self.user)
        self.assertEqual(upload.status, 'pending')
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(
            result['status_url'],
            reverse('captioning:analysis_status', kwargs={'id': upload.id})
        )
        submit.assert_called_once()

    def test_analysis_status_returns_result_url_when_complete(self):
        upload = UploadImage.objects.create(
            image=self._image_file(),
            original_name='sample.png',
            file_size=1,
            mime_type='image/png',
            width=32,
            height=32,
            uploaded_by=self.user,
            status='completed'
        )

        response = self.client.get(
            reverse('captioning:analysis_status', kwargs={'id': upload.id})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'status': 'completed',
            'result_url': reverse('captioning:result', kwargs={'id': upload.id})
        })

    def test_jpg_upload_validation_succeeds(self):
        buf = io.BytesIO()
        Image.new('RGB', (120, 90), color='red').save(buf, format='JPEG')
        jpg_file = SimpleUploadedFile('photo.jpg', buf.getvalue(), content_type='image/jpeg')

        with patch('apps.captioning.views.analysis_executor.submit') as submit:
            response = self.client.post(
                reverse('captioning:ajax_upload'),
                {'image': jpg_file}
            )

        self.assertEqual(response.status_code, 202)
        upload = UploadImage.objects.get(id=response.json()['upload_id'])
        self.assertEqual(upload.mime_type, 'image/jpeg')
        submit.assert_called_once()

    def test_clean_caption_and_post_processor(self):
        cleaned = clean_caption_text("a video player ' s profile profile  .")
        self.assertEqual(cleaned, "A video player's profile.")
        pp = PostProcessor()
        out = pp.process_caption(
            "a person riding a bicycle on a street",
            [{'label': 'person', 'confidence': 0.9, 'bbox': [10, 10, 100, 200]},
             {'label': 'bicycle', 'confidence': 0.85, 'bbox': [15, 100, 110, 220]}],
            '',
            {'scene_summary': 'Outdoor scene featuring 1 person and 1 bicycle.'},
        )
        self.assertIn('Roadside', out['scene_type'])
        self.assertTrue(len(out['detailed_caption']) > 20)

    def test_all_views_exports_and_feedback_work(self):
        upload = UploadImage.objects.create(
            image=self._image_file(),
            original_name='report & <test>.png',
            file_size=1024,
            mime_type='image/png',
            width=640,
            height=480,
            uploaded_by=self.user,
            status='completed',
        )
        failed_upload = UploadImage.objects.create(
            image=self._image_file(),
            original_name='broken.png',
            file_size=512,
            mime_type='image/png',
            width=64,
            height=64,
            uploaded_by=self.user,
            status='failed',
            error_message='boom',
        )
        analysis = AnalysisResult.objects.create(
            upload=upload,
            caption='A sample image caption',
            short_caption='Sample caption',
            detailed_caption='A sample detailed caption.',
            scene_summary='Outdoor scene.',
            scene_type='Outdoor Environment',
            clarity_score=0.82,
            clarity_label='high',
            resolution='640x480',
            blur_estimate='Low',
            brightness_level='Good',
            contrast_quality='High',
            reliability_note='High reliability',
            confidence_score=0.79,
            caption_confidence=0.86,
            detection_confidence=0.91,
            ocr_confidence=0.0,
            ocr_text='AT&T <News>',
            object_count=1,
            processing_time=1.2,
            complexity_score=0.33,
            primary_theme='nature',
        )
        DetectedObject.objects.create(
            analysis=analysis, label='person', confidence=0.91,
            bbox_x=10, bbox_y=20, bbox_w=120, bbox_h=240, quantity=1,
        )

        for url in [
            reverse('captioning:dashboard'),
            reverse('captioning:upload'),
            reverse('captioning:result', kwargs={'id': upload.id}),
            reverse('captioning:references', kwargs={'id': upload.id}),
            reverse('accounts:profile'),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, url)

        res_html = self.client.get(reverse('captioning:result', kwargs={'id': upload.id})).content.decode()
        self.assertIn('79%', res_html)
        self.assertIn('86%', res_html)
        self.assertIn('91%', res_html)
        self.assertIn('82%', res_html)
        self.assertIn('33%', res_html)

        hist_failed = self.client.get(reverse('captioning:history') + '?status=failed')
        self.assertEqual(hist_failed.status_code, 200)
        self.assertContains(hist_failed, 'broken.png')

        hist_today = self.client.get(reverse('captioning:history') + '?date=today')
        self.assertEqual(hist_today.status_code, 200)

        self.assertEqual(self.client.get(reverse('captioning:api_analyze', kwargs={'id': upload.id})).status_code, 200)
        self.assertEqual(self.client.get(reverse('captioning:export_json', kwargs={'id': upload.id})).status_code, 200)
        pdf_resp = self.client.get(reverse('captioning:export_pdf', kwargs={'id': upload.id}))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.content.startswith(b'%PDF'))

        fb_resp = self.client.post(
            reverse('captioning:api_feedback', kwargs={'id': upload.id}),
            {'rating': 5, 'comment': 'Great!', 'corrected_caption': ''}
        )
        self.assertEqual(fb_resp.status_code, 200)
        self.assertTrue(fb_resp.json()['success'])

        cs = CitationService()
        self.assertGreater(len(cs.get_model_references()), 0)
        self.assertGreater(len(cs.get_dataset_references()), 0)
        self.assertGreater(len(cs.get_documentation_references()), 0)

        with patch('apps.captioning.views.analysis_executor.submit') as submit:
            re_resp = self.client.post(
                reverse('captioning:reanalyze', kwargs={'id': failed_upload.id}),
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )
        self.assertEqual(re_resp.status_code, 202)
        submit.assert_called_once()

    def test_cross_user_privacy_and_auth_flows(self):
        alice_upload = UploadImage.objects.create(
            image=self._image_file(),
            original_name='alice_secret.png',
            file_size=500,
            mime_type='image/png',
            width=64,
            height=64,
            uploaded_by=self.user,
            status='completed',
        )
        AnalysisResult.objects.create(
            upload=alice_upload,
            caption='Private photo of Alice',
            scene_summary='Private.',
            clarity_score=0.8,
            clarity_label='high',
            reliability_note='Good',
            confidence_score=0.85,
            processing_time=1.0,
        )

        # Bob must NOT see Alice's upload anywhere
        self.client.force_login(self.other_user)
        bob_hist = self.client.get(reverse('captioning:history'))
        self.assertNotContains(bob_hist, 'alice_secret.png')
        bob_dash = self.client.get(reverse('captioning:dashboard'))
        self.assertNotContains(bob_dash, 'alice_secret.png')
        self.assertEqual(self.client.get(reverse('captioning:result', kwargs={'id': alice_upload.id})).status_code, 404)
        self.assertEqual(self.client.get(reverse('captioning:export_json', kwargs={'id': alice_upload.id})).status_code, 404)
        self.assertEqual(self.client.get(reverse('captioning:export_pdf', kwargs={'id': alice_upload.id})).status_code, 404)
        self.assertEqual(self.client.get(reverse('captioning:analysis_status', kwargs={'id': alice_upload.id})).status_code, 404)
        self.assertEqual(self.client.post(reverse('captioning:delete_upload', kwargs={'id': alice_upload.id})).status_code, 404)

        # Logged-out visitor sees zero private images and is redirected to login
        self.client.post(reverse('accounts:logout'))
        guest_dash = self.client.get(reverse('captioning:dashboard'))
        self.assertEqual(guest_dash.status_code, 200)
        self.assertNotContains(guest_dash, 'alice_secret.png')
        self.assertContains(guest_dash, 'Sign Up')
        self.assertEqual(self.client.get(reverse('captioning:history')).status_code, 302)
        self.assertEqual(self.client.get(reverse('captioning:upload')).status_code, 302)
        self.assertEqual(
            self.client.post(reverse('captioning:ajax_upload'), {'image': self._image_file()}).status_code,
            401,
        )

        # Login with EMAIL works
        login_resp = self.client.post(
            reverse('accounts:login'),
            {'identifier': 'alice@example.com', 'password': 'StrongPassword123!'},
        )
        self.assertEqual(login_resp.status_code, 302)
        self.assertContains(self.client.get(reverse('captioning:history')), 'alice_secret.png')

        # Sign Up works and creates a fresh isolated account
        self.client.post(reverse('accounts:logout'))
        signup_resp = self.client.post(
            reverse('accounts:signup'),
            {
                'username': 'charlie',
                'email': 'charlie@example.com',
                'password1': 'CharliePass987!',
                'password2': 'CharliePass987!',
            },
        )
        self.assertEqual(signup_resp.status_code, 302)
        self.assertTrue(User.objects.filter(username='charlie').exists())
        self.assertNotContains(self.client.get(reverse('captioning:history')), 'alice_secret.png')

        # Profile avatar upload & update works cleanly
        avatar_resp = self.client.post(
            reverse('accounts:profile'),
            {
                'email': 'charlie@example.com',
                'bio': 'Testing avatar upload',
                'avatar': self._image_file(),
            },
            follow=True,
        )
        self.assertEqual(avatar_resp.status_code, 200)
        charlie = User.objects.get(username='charlie')
        self.assertTrue(bool(charlie.avatar))
        self.assertEqual(charlie.bio, 'Testing avatar upload')
        profile_html = avatar_resp.content.decode()
        self.assertNotIn('Currently:', profile_html)
        self.assertNotIn('avatar-clear_id', profile_html)
        self.assertNotIn('Change:', profile_html)

    def test_inference_service_lazy_init(self):
        from .services.inference_service import InferenceService
        svc = InferenceService()
        self.assertIsNotNone(svc.caption_generator)
        self.assertIsNotNone(svc.object_detector)
        self.assertIsNotNone(svc.ocr_reader)
        self.assertIsNotNone(svc.gemini_analyzer)

    def test_gemini_hybrid_pipeline_and_fallback(self):
        from .services.inference_service import InferenceService

        upload = UploadImage.objects.create(
            image=self._image_file(),
            original_name='poster.png',
            file_size=1024,
            mime_type='image/png',
            width=32,
            height=32,
            uploaded_by=self.user,
            status='pending',
        )
        fake_gemini = {
            'caption': 'A dramatic movie poster for Fauzi featuring a lone warrior.',
            'short_caption': 'Fauzi movie poster',
            'detailed_caption': 'A dramatic poster showing Prabhas as Fauzi in the rain.',
            'deep_description': 'Rich cinematic poster with moody storm lighting and bold crimson typography.',
            'scene_type': 'Movie Poster',
            'scene_summary': 'Cinematic movie poster with prominent red title text.',
            'ocr_text': 'FAUZI\nA BATTALION WHO FIGHTS ALONE',
            'primary_theme': 'entertainment',
            'secondary_themes': ['people', 'art'],
            'mood': 'Dramatic',
            'visual_style': 'Cinematic Poster',
            'activities': [{'activity_name': 'Sitting', 'confidence': 0.9, 'rationale': 'Seated warrior'}],
            'objects': [{'label': 'person', 'confidence': 0.95, 'box_2d': [200, 300, 800, 700]}],
            'time_of_day': 'Night',
            'lighting_type': 'Dramatic / Low-Key',
            'confidence': 0.95,
        }
        svc = InferenceService()
        with patch.object(svc.gemini_analyzer, 'is_available', return_value=True), \
             patch.object(svc.gemini_analyzer, 'analyze', return_value=fake_gemini), \
             patch.object(svc.object_detector, '_find_local_yolo', return_value=None):
            res = svc.run_analysis(upload.id)

        self.assertEqual(res.scene_type, 'Movie Poster')
        self.assertIn('FAUZI', res.ocr_text)
        self.assertEqual(res.primary_theme, 'entertainment')
        self.assertEqual(res.object_count, 1)
        self.assertIn('Gemini Vision', res.metadata_analysis.get('analysis_engine', ''))
        upload.refresh_from_db()
        self.assertEqual(upload.status, 'completed')

    def test_pwa_mobile_nav_and_health_endpoints(self):
        sw_resp = self.client.get(reverse('captioning:service_worker'))
        self.assertEqual(sw_resp.status_code, 200)
        self.assertEqual(sw_resp['Service-Worker-Allowed'], '/')
        self.assertIn('CACHE_NAME', sw_resp.content.decode())

        off_resp = self.client.get(reverse('captioning:offline'))
        self.assertEqual(off_resp.status_code, 200)
        self.assertContains(off_resp, 'Offline')

        health_resp = self.client.get(reverse('captioning:health_check'))
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(health_resp.json()['status'], 'ok')
        self.assertIn('engine', health_resp.json())

        dash_html = self.client.get(reverse('captioning:dashboard')).content.decode()
        self.assertIn('manifest.json', dash_html)
        self.assertIn('mobile-bottom-nav', dash_html)
        self.assertIn('apple-touch-icon.png', dash_html)

        up_html = self.client.get(reverse('captioning:upload')).content.decode()
        self.assertIn('capture="environment"', up_html)
        self.assertIn('camera-btn', up_html)
