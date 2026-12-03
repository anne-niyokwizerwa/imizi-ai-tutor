"""Core health check and system activity API views."""
from django.conf import settings
from django.db import connection
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from .models import SystemActivityLog
from .serializers import SystemActivityLogSerializer


class HealthCheckView(APIView):
    """Public health check endpoint reporting DB connectivity and active AI provider."""

    permission_classes = (AllowAny,)

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_ok = False

        db_engine = settings.DATABASES["default"]["ENGINE"].split(".")[-1]
        return Response(
            {
                "status": "ok" if db_ok else "degraded",
                "service": "Imizi AI Tutor API",
                "database": {"connected": db_ok, "engine": db_engine},
                "ai_provider": settings.AI_CONFIG["PROVIDER"],
                "supported_languages": ["en", "rw"],
            },
            status=200 if db_ok else 503,
        )


class SystemActivityLogListView(generics.ListAPIView):
    """Administrator-only view of recent system activity."""

    permission_classes = (IsAdminRole,)
    serializer_class = SystemActivityLogSerializer
    queryset = SystemActivityLog.objects.select_related("actor").all()
