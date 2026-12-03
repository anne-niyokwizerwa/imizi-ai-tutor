"""Role-based DRF permission classes."""
from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Allow access only to users with the administrator role."""

    message = "Administrator privileges are required for this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin_role)


class IsTeacherOrAdminRole(BasePermission):
    """Allow access only to teachers and administrators."""

    message = "Teacher or administrator privileges are required for this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_teacher_or_admin)


class IsStudentRole(BasePermission):
    """Allow access only to authenticated student accounts."""

    message = "Student account privileges are required for this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.role == "student")
