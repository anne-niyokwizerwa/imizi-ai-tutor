from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AdminUserDetailView,
    AdminUserListCreateView,
    ClassroomOverviewView,
    CurrentUserView,
    CustomTokenObtainPairView,
    StudentRegisterView,
)

urlpatterns = [
    path("register/", StudentRegisterView.as_view(), name="auth-register"),
    path("login/", CustomTokenObtainPairView.as_view(), name="auth-login"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("me/", CurrentUserView.as_view(), name="auth-me"),
    path("classroom-overview/", ClassroomOverviewView.as_view(), name="classroom-overview"),
    path("users/", AdminUserListCreateView.as_view(), name="admin-user-list"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
]
