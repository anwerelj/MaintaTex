from django import template

from core.user_roles import get_user_profile, get_user_role


register = template.Library()


@register.simple_tag
def user_role(user):
    return get_user_role(user)


@register.simple_tag
def user_profile(user):
    return get_user_profile(user)
