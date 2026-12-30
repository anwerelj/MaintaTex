from .models import Profile


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'administrator'
    try:
        return user.profile.role
    except Profile.DoesNotExist:
        return None


def get_user_profile(user):
    """Return the Profile for an application user."""
    if not user.is_authenticated or user.is_superuser:
        return None
    try:
        return user.profile
    except Profile.DoesNotExist:
        return None
