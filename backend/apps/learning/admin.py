from django.contrib import admin

from .models import TopicProgress


@admin.register(TopicProgress)
class TopicProgressAdmin(admin.ModelAdmin):
    list_display = ("student", "chapter", "topic", "completed", "last_accessed_at")
    list_filter = ("completed", "chapter")
