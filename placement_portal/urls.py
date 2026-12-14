"""Root URL configuration for F-HIRE placement_portal."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from placements.views import protected_media_view

media_prefix = settings.MEDIA_URL.lstrip("/")

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/", include("placements.api_urls")),
    re_path(rf"^{media_prefix}(?P<file_path>.+)$", protected_media_view, name="protected_media"),
    path("", include("placements.urls")),
]
