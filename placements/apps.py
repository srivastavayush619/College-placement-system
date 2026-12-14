from django.apps import AppConfig


class PlacementsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "placements"
    verbose_name = "F-HIRE Campus Placement Management"

    def ready(self):
        import placements.signals  # noqa: F401
