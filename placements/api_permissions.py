"""Role-based DRF permission classes for F-HIRE API endpoints."""

from rest_framework.permissions import BasePermission

from .models import User


class IsStudentRole(BasePermission):
    message = "Student role required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.STUDENT
        )


class IsPlacementAdminRole(BasePermission):
    message = "Placement Department Admin role required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.PLACEMENT_ADMIN
        )


class IsManagementRole(BasePermission):
    message = "College Management role required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.MANAGEMENT
        )


class IsAdminOrManagementRole(BasePermission):
    message = "Placement Admin or College Management role required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in {User.Role.PLACEMENT_ADMIN, User.Role.MANAGEMENT}
        )
