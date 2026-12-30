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


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone_number')
    list_editable = ('role',)
    list_display_links = ('user',)
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email', 'phone_number')
    list_per_page = 10


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'machine_type', 'location', 'status')
    list_editable = ('status',)
    list_display_links = ('name',)
    list_filter = ('status', 'machine_type')
    search_fields = ('name', 'code', 'location')
    list_per_page = 10


@admin.register(Breakdown)
class BreakdownAdmin(admin.ModelAdmin):
    list_display = ('machine', 'category', 'priority', 'status', 'reported_by', 'breakdown_date')
    list_editable = ('status', 'priority')
    list_display_links = ('machine',)
    list_filter = ('status', 'priority', 'category')
    search_fields = ('machine__name', 'machine__code', 'description')
    list_per_page = 10


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = ('breakdown', 'technician', 'status', 'intervention_date')
    list_editable = ('status',)
    list_display_links = ('breakdown',)
    list_filter = ('status',)
    search_fields = ('breakdown__machine__name', 'technician__username', 'description')
    list_per_page = 10