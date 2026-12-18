from typing import ClassVar

from django.conf import settings
from django.db import models


class Video(models.Model):
    title = models.CharField('Название', max_length=120)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    file = models.FileField(upload_to='clips')
    cover = models.FileField(upload_to='covers')
    hidden = models.BooleanField('Скрыто', default=False)
    created = models.DateTimeField('Загружено', auto_now_add=True)

    class Meta:
        ordering: ClassVar = ['-created']
        verbose_name = 'ролик'
        verbose_name_plural = 'ролики'

    def __str__(self):
        return self.title


class Vote(models.Model):
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    value = models.SmallIntegerField(choices=[(1, 'Нравится'), (-1, 'Не нравится')])

    class Meta:
        constraints = (models.UniqueConstraint(fields=['video', 'user'], name='one_vote'),)


class Comment(models.Model):
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.CharField(max_length=1000)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar = ['-created']
