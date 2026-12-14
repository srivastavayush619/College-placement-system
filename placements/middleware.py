"""Authentication middleware enforcing single active session per account."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect


class SingleDeviceSessionMiddleware:
    """Log out older browser sessions if the account signed in on another device."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.path.startswith(settings.STATIC_URL):
            db_token = getattr(request.user, "active_session_token", "")
            session_token = request.session.get("active_session_token")
            if db_token and session_token != db_token:
                logout(request)
                messages.warning(
                    request,
                    "You have been logged out because your account was signed in on another device.",
                )
                return redirect("placements:login")

        return self.get_response(request)
