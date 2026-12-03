from django.contrib import admin

from .models import TutorFeedback, TutorMessage, TutorSession


@admin.register(TutorSession)
class TutorSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "chapter", "language", "updated_at")
    list_filter = ("language", "chapter")


@admin.register(TutorMessage)
class TutorMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "session", "sender", "mode", "created_at")
    list_filter = ("sender", "mode")


@admin.register(TutorFeedback)
class TutorFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "rating", "created_at")
    list_filter = ("rating",)
