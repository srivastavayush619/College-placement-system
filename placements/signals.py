"""Signal handlers to keep student offer count and highest category synchronized."""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Application


@receiver(post_save, sender=Application)
def sync_student_placement_on_save(sender, instance, **kwargs):
    instance.student.recalculate_placement_status(save=True)


@receiver(post_delete, sender=Application)
def sync_student_placement_on_delete(sender, instance, **kwargs):
    if instance.student_id:
        instance.student.recalculate_placement_status(save=True)
