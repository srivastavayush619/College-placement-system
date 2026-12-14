"""Signal handlers for placement offer syncing and single-device login enforcement."""

import uuid
from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Application, User


@receiver(post_save, sender=Application)
def sync_student_placement_on_save(sender, instance, **kwargs):
    instance.student.recalculate_placement_status(save=True)


@receiver(post_delete, sender=Application)
def sync_student_placement_on_delete(sender, instance, **kwargs):
    if instance.student_id:
        instance.student.recalculate_placement_status(save=True)


@receiver(user_logged_in)
def enforce_single_device_session_on_login(sender, request, user, **kwargs):
    """Rotate active_session_token on every login so only 1 device stays signed in."""
    token = uuid.uuid4().hex
    user.active_session_token = token
    User.objects.filter(pk=user.pk).update(active_session_token=token)
    if request is not None:
        request.session["active_session_token"] = token
