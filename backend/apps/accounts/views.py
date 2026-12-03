"""Views for authentication, user profiles, classroom overview, and admin user management."""
from django.db.models import Count
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.core.models import log_activity
from .models import User
from .permissions import IsAdminRole, IsTeacherOrAdminRole
from .serializers import (
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
    CustomTokenObtainPairSerializer,
    StudentRegisterSerializer,
    UserProfileUpdateSerializer,
    UserPublicSerializer,
)


class StudentRegisterView(APIView):
    """Public endpoint to create a new Senior 4 student account."""

    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = StudentRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        log_activity(
            actor=user,
            action="student_registered",
            target_type="user",
            target_id=str(user.pk),
            details={"preferred_language": user.preferred_language},
        )
        return Response(
            {
                "user": UserPublicSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    """JWT login endpoint supporting Student, Teacher, and Admin portals."""

    permission_classes = (AllowAny,)
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.user
        log_activity(
            actor=user,
            action="user_login",
            target_type="user",
            target_id=str(user.pk),
            details={"role": user.role},
        )
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """Retrieve or update the currently authenticated user's profile and language."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(UserPublicSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(
            actor=request.user,
            action="profile_updated",
            target_type="user",
            target_id=str(request.user.pk),
            details={"preferred_language": request.user.preferred_language},
        )
        return Response(UserPublicSerializer(request.user).data)


class ClassroomOverviewView(APIView):
    """Teacher & Admin view showing aggregated student counts and non-PII learner list."""

    permission_classes = (IsTeacherOrAdminRole,)

    def get(self, request):
        students = User.objects.filter(role=User.Role.STUDENT, is_active=True).order_by("-date_joined")
        lang_counts = dict(
            students.values("preferred_language")
            .annotate(total=Count("id"))
            .values_list("preferred_language", "total")
        )
        return Response(
            {
                "total_active_students": students.count(),
                "language_breakdown": {
                    "en": lang_counts.get("en", 0),
                    "rw": lang_counts.get("rw", 0),
                },
                "students": UserPublicSerializer(students[:50], many=True).data,
            }
        )


class AdminUserListCreateView(generics.ListCreateAPIView):
    """Administrator endpoint to list all accounts or create a user with a specific role."""

    permission_classes = (IsAdminRole,)
    queryset = User.objects.all().order_by("-date_joined")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminUserCreateSerializer
        return UserPublicSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_activity(
            actor=request.user,
            action="admin_created_user",
            target_type="user",
            target_id=str(user.pk),
            details={"created_role": user.role, "username": user.username},
        )
        return Response(UserPublicSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Administrator endpoint to inspect, update role/status, or deactivate an account."""

    permission_classes = (IsAdminRole,)
    queryset = User.objects.all()

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return AdminUserUpdateSerializer
        return UserPublicSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=partial, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated_user = serializer.save()
        log_activity(
            actor=request.user,
            action="admin_updated_user",
            target_type="user",
            target_id=str(updated_user.pk),
            details={"role": updated_user.role, "is_active": updated_user.is_active},
        )
        return Response(UserPublicSerializer(updated_user).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.pk == request.user.pk:
            return Response(
                {"detail": "Administrators cannot deactivate their own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        log_activity(
            actor=request.user,
            action="admin_deactivated_user",
            target_type="user",
            target_id=str(instance.pk),
            details={"username": instance.username},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
