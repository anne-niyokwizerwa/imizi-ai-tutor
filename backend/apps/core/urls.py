from django.urls import path

from .views import HealthCheckView, SystemActivityLogListView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="api-health"),
    path("activity/", SystemActivityLogListView.as_view(), name="api-activity-list"),
]
