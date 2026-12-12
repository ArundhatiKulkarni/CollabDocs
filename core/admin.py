
from django.contrib import admin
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

# Register all CollabDocs models
admin.site.register(User)
admin.site.register(Workspace)
admin.site.register(WorkspaceMember)
admin.site.register(Document)
admin.site.register(DocumentVersion)
admin.site.register(Comment)
admin.site.register(Tag)
admin.site.register(AuditLog)
