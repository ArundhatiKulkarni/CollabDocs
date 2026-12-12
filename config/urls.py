
from django.contrib import admin
from django.urls import path, include

from rest_framework.routers import DefaultRouter

from core.views import (
    UserViewSet,
    WorkspaceViewSet,
    WorkspaceMemberViewSet,
    DocumentViewSet,
    DocumentVersionViewSet,
    CommentViewSet,
    TagViewSet,
    AuditLogViewSet,
)

router = DefaultRouter()

router.register("users", UserViewSet, basename="user")
router.register("workspaces", WorkspaceViewSet, basename="workspace")
router.register("workspace-members", WorkspaceMemberViewSet, basename="workspace-member")
router.register("documents", DocumentViewSet, basename="document")
router.register("document-versions", DocumentVersionViewSet, basename="document-version")
router.register("comments", CommentViewSet, basename="comment")
router.register("tags", TagViewSet, basename="tag")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
]
