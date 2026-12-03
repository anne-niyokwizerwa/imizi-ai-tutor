from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "display_name", "role", "preferred_language", "grade_level", "is_active")
    list_filter = ("role", "preferred_language", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Imizi Tutor Profile",
            {"fields": ("role", "display_name", "preferred_language", "grade_level")},
        ),
    )
