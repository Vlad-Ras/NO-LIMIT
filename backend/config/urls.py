from django.conf import settings
from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.static import serve
from siteapp import accounts, views

urlpatterns = [
    path('static/<path:path>', serve, {'document_root': settings.STATIC_ROOT}),
    path('admin/', admin.site.urls),
    path('assets/<str:path>', serve, {'document_root': views.DIST / 'assets'}),
    path('', views.index),
    path('register/', views.index),
    path('login/', views.index),
    path('upload/', login_required(views.index)),
    path('moderation/', views.moderation),
    path('watch/<int:pk>/', views.index, name='watch'),
    path('api/session/', accounts.session),
    path('api/register/', accounts.authenticate_user, {'signup': True}),
    path('api/login/', accounts.authenticate_user),
    path('api/logout/', accounts.sign_out),
    path('api/videos/', views.feed),
    path('api/upload/', views.upload),
    path('api/videos/<int:pk>/', views.watch),
    path('api/videos/<int:pk>/vote/', views.vote),
    path('api/videos/<int:pk>/comment/', views.comment),
    path('api/videos/<int:pk>/visibility/', views.visibility),
    path('clip/<int:pk>/', views.stream),
    path('cover/<int:pk>/', views.cover),
]
