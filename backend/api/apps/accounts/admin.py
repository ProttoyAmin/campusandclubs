from django.contrib import admin
from . import models
from django.contrib.sessions.models import Session

# Register your models here.
admin.site.register(models.UserPreference)
admin.site.register(models.LoginRecord)
admin.site.register(models.UserSession)
admin.site.register(Session)

@admin.register(models.User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'name', 'id', 'created_at', 'updated_at', 'is_active')
    list_filter = ('is_active', 'is_private', 'created_at')
    search_fields = ('username', 'name', 'email')
    date_hierarchy = 'created_at'