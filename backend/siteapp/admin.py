from django.contrib import admin

from .models import Video


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'created', 'hidden')
    list_editable = ('hidden',)
    list_filter = ('hidden',)
    search_fields = ('title', 'author__username')
    fields = ('title', 'author', 'created', 'hidden')
    readonly_fields = ('title', 'author', 'created')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def view_on_site(self, obj):
        return f'/watch/{obj.pk}/'
