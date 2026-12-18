from mongoengine.errors import DoesNotExist

from .models import Profile


def get_user_role(user):
    """Return a user's application role, with superusers mapped to Administrator."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'administrator'
    try:
        return Profile.objects.get(user_id=user.username).role
    except DoesNotExist:
        return None


def get_user_profile(user):
    """Return the MongoDB profile for an application user."""
    if not user.is_authenticated or user.is_superuser:
        return None
    try:
        return Profile.objects.get(user_id=user.username)
    except DoesNotExist:
        return None
