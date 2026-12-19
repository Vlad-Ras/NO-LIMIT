import re

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Max, Q
from django.http import (
    FileResponse,
    Http404,
    HttpResponse,
    JsonResponse,
    StreamingHttpResponse,
)
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .accounts import moderator
from .models import Comment, Video, Vote
from .uploads import save_video

DIST = settings.BASE_DIR.parent / 'frontend' / 'dist'


def available(user):
    videos = Video.objects.select_related('author')
    return videos if moderator(user) else videos.filter(hidden=False)


@never_cache
@require_safe
def index(request, pk=None):
    if pk is not None:
        get_object_or_404(available(request.user).only('pk', 'author'), pk=pk)
    return FileResponse((DIST / 'index.html').open('rb'), content_type='text/html')


def moderation(request):
    if not moderator(request.user):
        raise PermissionDenied
    return index(request)


def video_data(video):
    return {
        'id': video.pk,
        'title': video.title,
        'author': video.author.username,
        'created': video.created,
        'hidden': video.hidden,
    }


@never_cache
@require_safe
def feed(request):
    query = request.GET.get('q', '').strip()[:120]
    videos = available(request.user)
    if query:
        # В SQLite поиск LIKE не учитывает регистр только для ASCII.
        videos = videos.filter(title__iregex=re.escape(query))
    return JsonResponse({'videos': [video_data(video) for video in videos]})


@require_POST
def upload(request):
    if not request.user.is_authenticated:
        raise PermissionDenied
    try:
        video = save_video(
            request.user, request.POST.get('title', '').strip(), request.FILES.get('video')
        )
    except ValidationError as exc:
        return JsonResponse({'error': exc.message}, status=400)
    return JsonResponse({'id': video.pk}, status=201)


def ratings(video, user):
    fields = {
        'likes': Count('pk', filter=Q(value=1)),
        'dislikes': Count('pk', filter=Q(value=-1)),
    }
    if user.is_authenticated:
        fields['mine'] = Max('value', filter=Q(user=user))
    return {'mine': None, **video.vote_set.aggregate(**fields)}


def comment_data(row):
    return {'id': row.pk, 'author': row.author.username, 'text': row.text, 'created': row.created}


@never_cache
@require_safe
def watch(request, pk):
    video = get_object_or_404(available(request.user), pk=pk)
    comments = video.comment_set.select_related('author')
    return JsonResponse(
        {
            **video_data(video),
            **ratings(video, request.user),
            'comments': [comment_data(row) for row in comments],
        }
    )


@require_POST
def visibility(request, pk):
    if not moderator(request.user):
        raise PermissionDenied
    video = get_object_or_404(Video, pk=pk)
    value = request.POST.get('hidden')
    if value not in ('0', '1'):
        return JsonResponse({'error': 'Выберите видимость ролика.'}, status=400)
    video.hidden = value == '1'
    video.save(update_fields=['hidden'])
    return JsonResponse({'hidden': video.hidden})


@require_POST
def vote(request, pk):
    if not request.user.is_authenticated:
        raise PermissionDenied
    video = get_object_or_404(available(request.user), pk=pk)
    value = request.POST.get('value')
    if value not in ('1', '-1'):
        return JsonResponse({'error': 'Некорректная оценка.'}, status=400)
    value = int(value)
    row, created = Vote.objects.get_or_create(
        video=video, user=request.user, defaults={'value': value}
    )
    if not created:
        if row.value == value:
            row.delete()
        else:
            row.value = value
            row.save(update_fields=['value'])
    return JsonResponse(ratings(video, request.user))


@require_POST
def comment(request, pk):
    if not request.user.is_authenticated:
        raise PermissionDenied
    video = get_object_or_404(available(request.user), pk=pk)
    text = request.POST.get('text', '').strip()
    if not 1 <= len(text) <= 1000:
        return JsonResponse({'error': 'Введите от 1 до 1000 символов.'}, status=400)
    row = Comment.objects.create(author=request.user, video=video, text=text)
    return JsonResponse(comment_data(row), status=201)


@never_cache
@require_safe
def cover(request, pk):
    video = get_object_or_404(available(request.user), pk=pk)
    try:
        if not video.cover:
            raise Http404
        cover_file = video.cover.open()
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(cover_file, content_type='image/jpeg')


def chunks(file, start, length):
    with file.open('rb') as source:
        source.seek(start)
        while length:
            block = source.read(min(length, 65536))
            if not block:
                break
            yield block
            length -= len(block)


@never_cache
@require_safe
def stream(request, pk):
    video = get_object_or_404(available(request.user), pk=pk)
    try:
        if not video.file:
            raise Http404
        size = video.file.size
    except FileNotFoundError as exc:
        raise Http404 from exc
    start, end = 0, size - 1
    interval = request.headers.get('Range') if request.method == 'GET' else None
    if interval:
        match = re.fullmatch(r'bytes=([0-9]{0,16})-([0-9]{0,16})', interval)
        invalid = HttpResponse(status=416, headers={'Content-Range': f'bytes */{size}'})
        if not match or not any(match.groups()):
            return invalid
        left, right = match.groups()
        if left:
            start = int(left)
            if right:
                end = min(end, int(right))
        else:
            start = max(0, size - int(right))
        if start > end:
            return invalid
    mime = 'video/mp4' if video.file.name.endswith('.mp4') else 'video/webm'
    length = end - start + 1
    body = () if request.method == 'HEAD' else chunks(video.file, start, length)
    response = StreamingHttpResponse(body, status=206 if interval else 200, content_type=mime)
    response['Accept-Ranges'] = 'bytes'
    response['Content-Length'] = length
    if interval:
        response['Content-Range'] = f'bytes {start}-{end}/{size}'
    return response
