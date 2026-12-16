from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.shortcuts import render, redirect
from mongoengine import DoesNotExist
from .models import Machine, Breakdown, Intervention, Profile


class MongoAdminSite(admin.AdminSite):
    site_header = 'MaintaTex MongoDB Admin'
    site_title = 'MongoDB Collections'
    index_title = 'Manage MongoDB Data'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            ('machines', self.admin_view(self.machines_view), 'machines'),
            ('breakdowns', self.admin_view(self.breakdowns_view), 'breakdowns'),
            ('interventions', self.admin_view(self.interventions_view), 'interventions'),
            ('profiles', self.admin_view(self.profiles_view), 'profiles'),
        ]
        return custom_urls + urls

    def machines_view(self, request):
        machines = Machine.objects.all()
        return render(request, 'admin/mongo_list.html', {
            'title': 'Machines',
            'objects': machines,
            'fields': ['name', 'code', 'machine_type', 'location', 'status'],
        })

    def breakdowns_view(self, request):
        breakdowns = Breakdown.objects.all()
        return render(request, 'admin/mongo_list.html', {
            'title': 'Breakdowns',
            'objects': breakdowns,
            'fields': ['machine', 'category', 'priority', 'status', 'breakdown_date'],
        })

    def interventions_view(self, request):
        interventions = Intervention.objects.all()
        return render(request, 'admin/mongo_list.html', {
            'title': 'Interventions',
            'objects': interventions,
            'fields': ['breakdown', 'technician_user_id', 'status', 'intervention_date'],
        })

    def profiles_view(self, request):
        profiles = Profile.objects.all()
        return render(request, 'admin/mongo_list.html', {
            'title': 'Profiles',
            'objects': profiles,
            'fields': ['user_id', 'role', 'phone_number'],
        })


mongo_admin_site = MongoAdminSite(name='mongo_admin')


# Unregister the original User admin
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    """Custom User admin with MongoDB-compatible profile."""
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


# Register MongoDB collections with custom admin
mongo_admin_site.register(Machine)
mongo_admin_site.register(Breakdown)
mongo_admin_site.register(Intervention)
mongo_admin_site.register(Profile)