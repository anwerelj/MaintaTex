from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Breakdown, Intervention, Machine, Profile


# Unregister the original User admin
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    """Custom User admin with Jazzmin UI."""
    list_display = ('username', 'email', 'first_name', 'is_staff', 'is_active')
    list_editable = ('is_active',)
    list_display_links = ('username',)
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_active')
    list_per_page = 10

    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )


admin.site.register(Profile)
admin.site.register(Machine)
admin.site.register(Breakdown)
admin.site.register(Intervention)