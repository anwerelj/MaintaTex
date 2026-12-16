from django.contrib import admin
from django.urls import include, path
from core.admin import mongo_admin_site

urlpatterns = [
    path('admin/', admin.site.urls),
    path('mongo/', mongo_admin_site.urls),
    path('', include('core.urls')),
]
