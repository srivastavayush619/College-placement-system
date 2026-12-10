from django.apps import AppConfig


class PlacementsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "placements"
    verbose_name = "College Placement Management"

    def ready(self):
        import placements.signals  # noqa: F401
