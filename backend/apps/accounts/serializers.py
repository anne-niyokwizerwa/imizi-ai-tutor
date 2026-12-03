"""Serializers for authentication, profile management, and admin user management."""
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


class UserPublicSerializer(serializers.ModelSerializer):
    """Safe user representation with minimal PII."""

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "display_name",
            "role",
            "preferred_language",
            "grade_level",
            "is_active",
            "date_joined",
        )
        read_only_fields = fields


class StudentRegisterSerializer(serializers.ModelSerializer):
    """Public registration restricted strictly to student accounts with minimal PII."""

    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})
    password_confirm = serializers.CharField(
        write_only=True, min_length=8, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = (
            "username",
            "display_name",
            "preferred_language",
            "password",
            "password_confirm",
        )

    def validate_username(self, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise serializers.ValidationError("Username must be at least 3 characters long.")
        return cleaned

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        candidate_user = User(
            username=attrs.get("username", ""),
            display_name=attrs.get("display_name", ""),
        )
        validate_password(attrs["password"], user=candidate_user)
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        display_name = validated_data.get("display_name") or validated_data["username"]
        user = User.objects.create_user(
            username=validated_data["username"],
            password=password,
            display_name=display_name,
            preferred_language=validated_data.get("preferred_language", User.Language.ENGLISH),
            role=User.Role.STUDENT,
            grade_level="S4",
        )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT serializer that includes user profile and optional portal-role verification."""

    portal_role = serializers.ChoiceField(
        choices=User.Role.choices,
        required=False,
        write_only=True,
    )

    def validate(self, attrs):
        portal_role = attrs.pop("portal_role", None)
        data = super().validate(attrs)
        if portal_role and self.user.role != portal_role:
            raise serializers.ValidationError(
                {
                    "detail": (
                        f"This account has role '{self.user.role}'. "
                        f"Please sign in using the {self.user.get_role_display()} portal."
                    )
                }
            )
        data["user"] = UserPublicSerializer(self.user).data
        return data


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Allows any authenticated user to update display name and language preference."""

    class Meta:
        model = User
        fields = ("display_name", "preferred_language")


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """Allows administrators to create student, teacher, or admin accounts."""

    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "display_name",
            "role",
            "preferred_language",
            "grade_level",
            "password",
        )
        read_only_fields = ("id",)

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = validated_data.get("role", User.Role.STUDENT)
        display_name = validated_data.get("display_name") or validated_data["username"]
        return User.objects.create_user(
            username=validated_data["username"],
            password=password,
            display_name=display_name,
            role=role,
            preferred_language=validated_data.get("preferred_language", User.Language.ENGLISH),
            grade_level=validated_data.get("grade_level", "S4" if role == User.Role.STUDENT else ""),
            is_staff=(role == User.Role.ADMIN),
        )


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """Allows administrators to update user role, status, and display preferences."""

    class Meta:
        model = User
        fields = ("display_name", "role", "preferred_language", "grade_level", "is_active")

    def validate(self, attrs):
        request = self.context.get("request")
        instance = self.instance
        if request and instance and request.user.pk == instance.pk:
            if attrs.get("is_active") is False:
                raise serializers.ValidationError(
                    {"is_active": "Administrators cannot deactivate their own active account."}
                )
            if "role" in attrs and attrs["role"] != User.Role.ADMIN:
                raise serializers.ValidationError(
                    {"role": "Administrators cannot remove their own administrator role."}
                )
        return attrs
