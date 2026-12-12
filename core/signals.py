
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from .models import Document, AuditLog


@receiver(
    pre_save,
    sender=Document,
    dispatch_uid="document_capture_creation_state",
)
def capture_document_creation_state(sender, instance, **kwargs):
    # True for a new Document, False for an existing Document.
    instance._was_adding = instance._state.adding


@receiver(
    post_save,
    sender=Document,
    dispatch_uid="document_audit_log",
)
def create_document_audit_log(sender, instance, created, raw=False, **kwargs):

    if raw:
        return

    if instance._was_adding:
        action = AuditLog.ActionChoices.CREATED
    else:
        action = AuditLog.ActionChoices.UPDATED

    AuditLog.objects.create(
        actor=instance.created_by,
        action=action,
        model_name="Document",
        object_id=str(instance.id),
    )
