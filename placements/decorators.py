"""Role-Based Access Control (RBAC) decorators for views."""

from functools import wraps
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render


def role_required(*allowed_roles):
    """Restrict view access to authenticated users holding one of allowed_roles."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role not in allowed_roles:
                messages.error(
                    request,
                    "Access denied: you do not have permission to view this page.",
                )
                return render(request, "shared/403.html", status=403)
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
