import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings
from imageio_ffmpeg import get_ffmpeg_exe

from .models import Comment, Video, Vote


class VideoTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=tmp.name))
        self.user = User.objects.create_user('rider')
        self.client.force_login(self.user)

    @patch('siteapp.uploads.make_cover', return_value=b'cover')
    @patch('siteapp.models.Video.save', side_effect=DatabaseError)
    def test_failed_save_removes_files(self, save, cover):
        clip = SimpleUploadedFile('clip.mp4', b'0000ftypisom')
        with self.assertRaises(DatabaseError):
            self.client.post('/api/upload/', {'video': clip, 'title': 'Заезд'})
        self.assertFalse(any(f.is_file() for f in Path(settings.MEDIA_ROOT).rglob('*')))

    def test_search_cyrillic_and_literal_symbols(self):
        Video.objects.create(title='Спуск (дубль 1)', author=self.user)
        Video.objects.create(title='Спуск 2', author=self.user, hidden=True)
        for query in ('СПУСК', 'спуск', '(дубль'):
            result = self.client.get('/api/videos/', {'q': query})
            self.assertEqual([row['title'] for row in result.json()['videos']], ['Спуск (дубль 1)'])

    def test_missing_media(self):
        video = Video.objects.create(
            title='Спуск', author=self.user, file='clips/lost.mp4', cover='covers/lost.jpg'
        )
        for path in ('clip', 'cover'):
            self.assertEqual(self.client.get(f'/{path}/{video.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/cover/{video.pk}/').status_code, 405)

    def test_invalid(self):
        fake = SimpleUploadedFile('fake.mp4', b'not video')
        self.assertEqual(
            self.client.post('/api/upload/', {'video': fake, 'title': 'Test'}).status_code, 400
        )
        self.assertFalse(Video.objects.exists())

    def test_guest_permissions(self):
        self.client.logout()
        self.assertEqual(self.client.get('/upload/').status_code, 302)
        self.assertEqual(self.client.post('/api/videos/1/vote/', {'value': '1'}).status_code, 403)

    def test_invalid_container(self):
        fake = SimpleUploadedFile('broken.mp4', b'0000ftypisominvalid')
        response = self.client.post('/api/upload/', {'video': fake, 'title': 'Заезд'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Не удалось прочитать', response.json()['error'])
        self.assertFalse(Video.objects.exists())

    @override_settings(FILE_UPLOAD_MAX_MEMORY_SIZE=0)
    def test_webm_disk_upload(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'clip.webm'
            subprocess.run(
                [
                    get_ffmpeg_exe(),
                    '-v',
                    'error',
                    '-f',
                    'lavfi',
                    '-i',
                    'testsrc2=size=160x90:duration=1',
                    '-c:v',
                    'libvpx',
                    str(path),
                ],
                check=True,
            )
            data = path.read_bytes()
            response = self.client.post(
                '/api/upload/', {'video': SimpleUploadedFile(path.name, data), 'title': 'Спуск'}
            )
        self.assertEqual(response.status_code, 201)
        video = Video.objects.get()
        self.assertEqual(video.file.size, len(data))
        self.assertTrue(video.cover.size)
        response = self.client.head(f'/clip/{video.pk}/')
        self.assertEqual(response['Content-Type'], 'video/webm')
        self.assertEqual(int(response['Content-Length']), len(data))

    def test_upload_and_moderation(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'test.mp4'
            subprocess.run(
                [
                    get_ffmpeg_exe(),
                    '-v',
                    'error',
                    '-f',
                    'lavfi',
                    '-i',
                    'testsrc2=size=160x90:duration=1',
                    str(path),
                ],
                check=True,
            )
            data = path.read_bytes()
            response = self.client.post(
                '/api/upload/', {'video': SimpleUploadedFile(path.name, data), 'title': 'Заезд'}
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['id'], 1)
        video = Video.objects.get()
        self.assertTrue(video.cover.size)
        self.assertEqual(self.client.get('/admin/siteapp/video/').status_code, 302)
        for value, expected in [(1, 1), (-1, -1), (-1, None)]:
            self.client.post('/api/videos/1/vote/', {'value': value})
            self.assertEqual(Vote.objects.values_list('value', flat=True).first(), expected)
        self.client.post('/api/videos/1/comment/', {'text': '<b>текст</b>'})
        self.assertEqual(
            self.client.get('/api/videos/1/').json()['comments'][0]['text'], '<b>текст</b>'
        )
        self.client.logout()
        self.assertEqual(self.client.get('/upload/').status_code, 302)
        self.assertEqual(
            self.client.post('/api/videos/1/comment/', {'text': 'Guest'}).status_code, 403
        )
        self.assertEqual(Comment.objects.count(), 1)
        for interval, expected in [('0-9', data[:10]), ('-3', data[-3:]), ('20-', data[20:])]:
            result = self.client.get('/clip/1/', HTTP_RANGE='bytes=' + interval)
            self.assertEqual(result.status_code, 206)
            self.assertEqual(b''.join(result.streaming_content), expected)
            result.close()
        self.assertEqual(self.client.get('/clip/1/', HTTP_RANGE='bytes=8-5').status_code, 416)
        admin = User.objects.create_superuser('moderator')
        self.client.force_login(admin)
        self.assertContains(self.client.get('/admin/siteapp/video/'), 'Заезд')
        self.client.post('/admin/siteapp/video/1/change/', {'hidden': 'on', '_save': 'Save'})
        video.refresh_from_db()
        self.assertTrue(video.hidden)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get('/api/videos/').json()['videos'], [])
        for url in ['/watch/1/', '/api/videos/1/', '/clip/1/', '/cover/1/']:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post('/api/videos/1/vote/', {'value': 1}).status_code, 404)

    def test_account_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        credentials = {
            'username': 'new_rider',
            'password1': 'Snow+Ride974!',
            'password2': 'Snow+Ride974!',
        }
        self.assertEqual(client.post('/api/register/', credentials).status_code, 403)

        def post(url, data):
            token = client.get('/api/session/').json()['csrf']
            return client.post(url, data, HTTP_X_CSRFTOKEN=token)

        self.assertEqual(post('/api/register/', credentials).status_code, 200)
        self.assertEqual(client.get('/api/session/').json()['username'], 'new_rider')
        self.assertEqual(post('/api/logout/', {}).status_code, 200)
        self.assertFalse(client.get('/api/session/').json()['username'])
        self.assertEqual(
            post('/api/login/', {'username': 'new_rider', 'password': 'wrong'}).status_code, 400
        )
        self.assertEqual(
            post(
                '/api/login/', {'username': 'new_rider', 'password': credentials['password1']}
            ).status_code,
            200,
        )

    def test_visibility_api(self):
        video = Video.objects.create(title='Спуск', author=self.user)
        url = f'/api/videos/{video.pk}/visibility/'
        self.assertEqual(self.client.post(url, {'hidden': '1'}).status_code, 403)
        self.assertEqual(self.client.get('/moderation/').status_code, 403)
        moderator = User.objects.create_superuser('admin')
        self.client.force_login(moderator)
        self.assertTrue(self.client.post(url, {'hidden': '1'}).json()['hidden'])
        self.assertEqual(Client().get('/api/videos/').json()['videos'], [])
        self.assertEqual(Client().get(f'/api/videos/{video.pk}/').status_code, 404)
        self.assertFalse(self.client.post(url, {'hidden': '0'}).json()['hidden'])
        self.assertEqual(len(Client().get('/api/videos/').json()['videos']), 1)

    def test_ratings_in_one_query(self):
        from django.contrib.auth.models import AnonymousUser

        from .views import ratings

        video = Video.objects.create(title='Спуск', author=self.user)
        other = User.objects.create_user('viewer')
        Vote.objects.create(user=self.user, video=video, value=-1)
        Vote.objects.create(user=other, video=video, value=1)
        for viewer, mine in [(self.user, -1), (other, 1), (AnonymousUser(), None)]:
            with self.assertNumQueries(1):
                result = ratings(video, viewer)
            self.assertEqual(result, {'likes': 1, 'dislikes': 1, 'mine': mine})

    def test_empty_file_fields(self):
        video = Video.objects.create(title='Без файлов', author=self.user)
        for path in ('clip', 'cover'):
            self.assertEqual(self.client.get(f'/{path}/{video.pk}/').status_code, 404)

    def test_head_returns_full_metadata(self):
        video = Video.objects.create(
            title='Склон', author=self.user, file=SimpleUploadedFile('ski.mp4', b'abcdef')
        )
        url = f'/clip/{video.pk}/'
        response = self.client.head(url, HTTP_RANGE='bytes=1-2')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Length'], '6')
        self.assertNotIn('Content-Range', response)
        self.assertEqual(b''.join(response.streaming_content), b'')
        partial = self.client.get(url, HTTP_RANGE='bytes=1-2')
        self.assertEqual(partial.status_code, 206)
        self.assertEqual(b''.join(partial.streaming_content), b'bc')
