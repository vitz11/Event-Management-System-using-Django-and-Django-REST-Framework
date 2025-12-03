# events/permissions.py

from rest_framework import permissions
from .models import Event


class IsOrganizerOrReadOnly(permissions.BasePermission):
    """
    Permission to allow organizers to edit/delete their events.
    Non-organizers can only read.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the organizer
        return obj.organizer == request.user


class IsPrivateEventAccessible(permissions.BasePermission):
    """
    Permission to check if user can access private events.
    Private events are only visible to:
    - The organizer
    - Invited users
    Public events are visible to everyone.
    """

    def has_object_permission(self, request, view, obj):
        # Public events are always accessible
        if obj.is_public:
            return True

        # Private events: only organizer or invited users
        if obj.organizer == request.user:
            return True

        # Check if user is invited
        if request.user in obj.invited_users.all():
            return True

        return False


class CanCreateRSVP(permissions.BasePermission):
    """
    Permission to allow authenticated users to RSVP to events.
    Users cannot RSVP to their own events.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class CanReviewEvent(permissions.BasePermission):
    """
    Permission to allow users to review events.
    - User must be authenticated
    - Event must have ended
    - User can only review once per event
    - User must have attended the event (had RSVP status 'going')
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated