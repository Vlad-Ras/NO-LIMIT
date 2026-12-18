import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import TemporaryUploadedFile
from django.db import DatabaseError
from imageio_ffmpeg import get_ffmpeg_exe

from .models import Video


def make_cover(path, container):
    command = [
        get_ffmpeg_exe(),
        '-nostdin',
        '-v',
        'error',
        '-protocol_whitelist',
        'file,pipe',
        '-f',
        container,
        '-i',
        str(path),
        '-map',
        '0:V:0',
        '-frames:v',
        '1',
        '-vf',
        'scale=640:640:force_original_aspect_ratio=decrease',
        '-f',
        'image2pipe',
        '-c:v',
        'mjpeg',
        'pipe:1',
    ]
    try:
        result = subprocess.run(command, timeout=30, check=True, capture_output=True)
    except subprocess.TimeoutExpired as exc:
        raise ValidationError('Создание обложки заняло больше 30 секунд.') from exc
    except subprocess.CalledProcessError as exc:
        raise ValidationError('Не удалось прочитать видео. Проверьте файл.') from exc
    if not result.stdout:
        raise ValidationError('В файле нет видеокадров.')
    return result.stdout


def save_video(author, title, source):
    if not 1 <= len(title) <= 120:
        raise ValidationError('Введите название до 120 символов.')
    if not source or not 0 < source.size <= 250 * 1024**2:
        raise ValidationError('Выберите видео до 250 МБ.')

    header = source.read(64)
    source.seek(0)
    if header[4:8] == b'ftyp' and header[8:12] != b'qt  ':
        container, suffix = 'mov', '.mp4'
    elif header.startswith(bytes.fromhex('1a45dfa3')) and b'webm' in header:
        container, suffix = 'matroska', '.webm'
    else:
        raise ValidationError('Выберите ролик MP4 или WebM.')

    if isinstance(source, TemporaryUploadedFile):
        cover = make_cover(source.temporary_file_path(), container)
    else:
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'source'
            path.write_bytes(source.read())
            source.seek(0)
            cover = make_cover(path, container)

    key = uuid4().hex
    video = Video(author=author, title=title)
    try:
        video.file.save(key + suffix, source, save=False)
        video.cover.save(key + '.jpg', ContentFile(cover), save=False)
        video.save()
    except (DatabaseError, OSError):
        video.file.delete(save=False)
        video.cover.delete(save=False)
        raise
    return video
