
from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import (
    User,
    Workspace,
    WorkspaceMember,
    Document,
    DocumentVersion,
    Comment,
    Tag,
    AuditLog,
)

from .serializers import (
    UserSerializer,
    WorkspaceSerializer,
    WorkspaceMemberSerializer,
    DocumentSerializer,
    DocumentVersionSerializer,
    CommentSerializer,
    TagSerializer,
    AuditLogSerializer,
)


# 1. USER VIEWSET
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["first_name", "last_name", "email"]
    ordering_fields = ["created_at", "first_name"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        return [IsAuthenticated()]


# 2. WORKSPACE VIEWSET
class WorkspaceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = WorkspaceSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name", "owner__email"]
    ordering_fields = ["name", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = Workspace.objects.select_related(
            "owner"
        ).annotate(
            total_members=Count("members", distinct=True),
            total_documents=Count("documents", distinct=True),
        )

        if self.request.user.is_authenticated:
            queryset = queryset.filter(
                Q(owner=self.request.user)
                | Q(members__user=self.request.user)
            ).distinct()

        name = self.request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__icontains=name)

        active = self.request.query_params.get("is_active")
        if active is not None:
            queryset = queryset.filter(is_active=active.lower() == "true")

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        workspace = serializer.save(owner=self.request.user)

        WorkspaceMember.objects.create(
            workspace=workspace,
            user=self.request.user,
            role=WorkspaceMember.RoleChoices.ADMIN,
        )

    
    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        workspace = self.get_object()

        member_ids = list(
            workspace.members.values_list(
                "user_id",
                flat=True
            )
        )

        return Response({
            "workspace_id": str(workspace.id),
            "workspace_name": workspace.name,
            "member_count": len(member_ids),
            "member_ids": member_ids,
            "document_count": workspace.documents.count(),
        })


# 3. WORKSPACE MEMBER VIEWSET
class WorkspaceMemberViewSet(viewsets.ModelViewSet):
    serializer_class = WorkspaceMemberSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["user__email", "workspace__name"]
    ordering_fields = ["joined_at", "role"]
    ordering = ["-joined_at"]

    def get_queryset(self):
        queryset = WorkspaceMember.objects.select_related(
            "user", "workspace"
        )

        workspace_id = self.request.query_params.get("workspace")
        if workspace_id:
            queryset = queryset.filter(workspace_id=workspace_id)

        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role)

        return queryset

    def create(self, request, *args, **kwargs):

        workspace_id = request.data.get("workspace")
        user_id = request.data.get("user")

        # Check duplicate membership before serializer validation
        if workspace_id and user_id:
            already_exists = WorkspaceMember.objects.filter(
                workspace_id=workspace_id,
                user_id=user_id
            ).exists()

            if already_exists:
                return Response(
                    {
                        "error": "This user is already a member of this workspace."
                    },
                    status=status.HTTP_409_CONFLICT
                )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                self.perform_create(serializer)

        except IntegrityError:
            return Response(
                {
                    "error": "This user is already a member of this workspace."
                },
                status=status.HTTP_409_CONFLICT
            )

        headers = self.get_success_headers(serializer.data)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers
        )


# 4. DOCUMENT VIEWSET
class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["title", "content"]
    ordering_fields = ["title", "updated_at", "status"]
    ordering = ["-updated_at"]

    def get_queryset(self):
        queryset = Document.objects.select_related(
            "workspace", "created_by"
        ).annotate(
            total_comments=Count("comments", distinct=True),
            total_versions=Count("versions", distinct=True),
        )

        workspace = self.request.query_params.get("workspace")
        if workspace:
            queryset = queryset.filter(workspace_id=workspace)

        status_value = self.request.query_params.get("status")
        if status_value:
            queryset = queryset.filter(status=status_value)

        title = self.request.query_params.get("title")
        if title:
            queryset = queryset.filter(title__icontains=title)

        search = self.request.query_params.get("q")
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(content__icontains=search)
            )

        status_list = self.request.query_params.get("statuses")
        if status_list:
            queryset = queryset.filter(
                status__in=status_list.split(",")
            )
        # Filter documents updated after a date
        updated_after = self.request.query_params.get("updated_after")
        if updated_after:
            queryset = queryset.filter(
                updated_at__gte=updated_after
    )

# Filter documents updated before a date
        updated_before = self.request.query_params.get("updated_before")
        if updated_before:
            queryset = queryset.filter(
                updated_at__lte=updated_before
    )

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        document = serializer.save(created_by=self.request.user)

        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=1,
            saved_by=self.request.user,
        )

    @transaction.atomic
    def perform_update(self, serializer):
        document = serializer.save()

        latest_version = document.versions.order_by(
            "-version_number"
        ).first()

        next_version = (
            latest_version.version_number + 1
            if latest_version else 1
        )

        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=next_version,
            saved_by=self.request.user,
        )

    @action(detail=True, methods=["get"])
    def summary(self, request, pk=None):
        document = self.get_object()

        return Response({
            "document_id": str(document.id),
            "title": document.title,
            "status": document.status,
            "comment_count": document.comments.count(),
            "version_count": document.versions.count(),
            "tag_count": document.tags.count(),
        })

    @action(detail=True, methods=["get"])
    def tags(self, request, pk=None):
        document = self.get_object()
        tags = document.tags.all()

        return Response(TagSerializer(tags, many=True).data)

    @action(detail=True, methods=["get"])
    def versions(self, request, pk=None):
        document = self.get_object()
        versions = document.versions.select_related(
            "saved_by", "document"
        ).order_by("-version_number")

        return Response(
            DocumentVersionSerializer(versions, many=True).data
        )


# 5. DOCUMENT VERSION VIEWSET
class DocumentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DocumentVersionSerializer

    def get_queryset(self):
        queryset = DocumentVersion.objects.select_related(
            "document", "saved_by"
        )

        document_id = self.request.query_params.get("document")
        if document_id:
            queryset = queryset.filter(document_id=document_id)

        return queryset


# 6. COMMENT VIEWSET
class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["content", "author__email"]
    ordering_fields = ["created_at"]
    ordering = ["created_at"]

    def get_queryset(self):
        queryset = Comment.objects.select_related(
            "document", "author", "parent"
        ).annotate(
            total_replies=Count("replies", distinct=True)
        )

        document = self.request.query_params.get("document")
        if document:
            queryset = queryset.filter(document_id=document)

        author = self.request.query_params.get("author")
        if author:
            queryset = queryset.filter(author_id=author)

        parent = self.request.query_params.get("parent")
        if parent:
            queryset = queryset.filter(parent_id=parent)

        return queryset

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=["get"])
    def replies(self, request, pk=None):
        comment = self.get_object()
        replies = comment.replies.select_related(
            "author", "document", "parent"
        )

        return Response(
            CommentSerializer(replies, many=True).data
        )


# 7. TAG VIEWSET
class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name"]
    ordering_fields = ["name"]
    ordering = ["name"]

    def get_queryset(self):
        queryset = Tag.objects.prefetch_related(
            "documents"
        ).annotate(
            total_documents=Count("documents", distinct=True)
        )

        name = self.request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__icontains=name)

        return queryset


# 8. AUDIT LOG VIEWSET
class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        queryset = AuditLog.objects.select_related("actor").all()

        action_value = self.request.query_params.get("action")
        if action_value:
            queryset = queryset.filter(action=action_value)

        model_name = self.request.query_params.get("model_name")
        if model_name:
            queryset = queryset.filter(model_name=model_name)

        actor = self.request.query_params.get("actor")
        if actor:
            queryset = queryset.filter(actor_id=actor)

        return queryset.order_by("-timestamp")
