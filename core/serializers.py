
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    Workspace,
    WorkspaceMember,
    Document,
    DocumentVersion,
    Comment,
    Tag,
    AuditLog,
)

User = get_user_model()


# 1. USER SERIALIZER
class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "password",
            "created_at",
            "is_active",
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()
        return instance


# 2. WORKSPACE SERIALIZER
class WorkspaceSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(
        source="owner.email",
        read_only=True
    )
    member_count = serializers.SerializerMethodField()
    document_count = serializers.SerializerMethodField()

    class Meta:
        model = Workspace
        fields = [
            "id",
            "name",
            "owner",
            "owner_email",
            "is_active",
            "created_at",
            "member_count",
            "document_count",
        ]
        read_only_fields = ["id", "owner", "created_at"]

    def get_member_count(self, obj):
        if hasattr(obj, "total_members"):
            return obj.total_members
        return obj.members.count()

    def get_document_count(self, obj):
        if hasattr(obj, "total_documents"):
            return obj.total_documents
        return obj.documents.count()

    def validate_name(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError(
                "Workspace name must contain at least 3 characters."
            )
        return value.strip()


# 3. WORKSPACE MEMBER SERIALIZER
class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )
    workspace_name = serializers.CharField(
        source="workspace.name",
        read_only=True
    )

    class Meta:
        model = WorkspaceMember
        fields = [
            "id",
            "workspace",
            "workspace_name",
            "user",
            "user_email",
            "role",
            "joined_at",
        ]
        read_only_fields = ["id", "joined_at"]

    def validate(self, data):
        workspace = data.get(
            "workspace",
            getattr(self.instance, "workspace", None)
        )
        user = data.get(
            "user",
            getattr(self.instance, "user", None)
        )

        if workspace and user:
            existing = WorkspaceMember.objects.filter(
                workspace=workspace,
                user=user
            )

            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise serializers.ValidationError(
                    "This user is already a member of this workspace."
                )

        return data


# 4. DOCUMENT SERIALIZER
class DocumentSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(
        source="created_by.email",
        read_only=True
    )
    comment_count = serializers.SerializerMethodField()
    version_count = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "content",
            "workspace",
            "created_by",
            "created_by_email",
            "status",
            "updated_at",
            "comment_count",
            "version_count",
        ]
        read_only_fields = [
            "id",
            "created_by",
            "updated_at",
        ]

    def get_comment_count(self, obj):
        if hasattr(obj, "total_comments"):
            return obj.total_comments
        return obj.comments.count()

    def get_version_count(self, obj):
        if hasattr(obj, "total_versions"):
            return obj.total_versions
        return obj.versions.count()

    def validate(self, data):
        title = data.get(
            "title",
            getattr(self.instance, "title", "")
        )
        content = data.get(
            "content",
            getattr(self.instance, "content", "")
        )

        if not title or not title.strip():
            raise serializers.ValidationError(
                {"title": "Document title cannot be empty."}
            )

        if not content or not content.strip():
            raise serializers.ValidationError(
                {"content": "Document content cannot be empty."}
            )

        return data


# 5. DOCUMENT VERSION SERIALIZER
class DocumentVersionSerializer(serializers.ModelSerializer):
    saved_by_email = serializers.EmailField(
        source="saved_by.email",
        read_only=True
    )

    class Meta:
        model = DocumentVersion
        fields = [
            "id",
            "document",
            "content",
            "version_number",
            "saved_by",
            "saved_by_email",
            "saved_at",
        ]
        read_only_fields = ["id", "saved_at"]

    def validate_version_number(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Version number must be at least 1."
            )
        return value


# 6. COMMENT SERIALIZER
class CommentSerializer(serializers.ModelSerializer):
    author_email = serializers.EmailField(
        source="author.email",
        read_only=True
    )
    replies_count = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            "id",
            "document",
            "author",
            "author_email",
            "content",
            "parent",
            "created_at",
            "replies_count",
        ]
        read_only_fields = [
            "id",
            "author",
            "created_at",
        ]

    def get_replies_count(self, obj):
        if hasattr(obj, "total_replies"):
            return obj.total_replies
        return obj.replies.count()

    def validate(self, data):
        content = data.get(
            "content",
            getattr(self.instance, "content", "")
        )

        document = data.get(
            "document",
            getattr(self.instance, "document", None)
        )

        parent = data.get(
            "parent",
            getattr(self.instance, "parent", None)
        )

        if not content or not content.strip():
            raise serializers.ValidationError(
                {"content": "Comment cannot be empty."}
            )

        if parent:
            if document and parent.document_id != document.id:
                raise serializers.ValidationError(
                    {"parent": "Parent comment must belong to the same document."}
                )

            if self.instance and parent.pk == self.instance.pk:
                raise serializers.ValidationError(
                    {"parent": "A comment cannot be its own parent."}
                )

        return data


# 7. TAG SERIALIZER
class TagSerializer(serializers.ModelSerializer):
    document_count = serializers.SerializerMethodField()

    documents = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Document.objects.all(),
        required=False
    )

    class Meta:
        model = Tag
        fields = [
            "id",
            "name",
            "documents",
            "document_count",
        ]
        read_only_fields = ["id"]

    def get_document_count(self, obj):
        if hasattr(obj, "total_documents"):
            return obj.total_documents
        return obj.documents.count()

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Tag name cannot be empty."
            )

        return value


# 8. AUDIT LOG SERIALIZER
class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(
        source="actor.email",
        read_only=True
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "action",
            "model_name",
            "object_id",
            "timestamp",
        ]
        read_only_fields = fields
