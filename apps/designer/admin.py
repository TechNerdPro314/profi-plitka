from django.contrib import admin

from .models import DesignProject


@admin.register(DesignProject)
class DesignProjectAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "user",
        "session_key",
        "room_width",
        "room_depth",
        "room_height",
        "total_area",
        "total_price",
        "updated_at",
    )
    list_filter = ("created_at", "updated_at")
    search_fields = ("name", "user__username", "user__email", "session_key")
    readonly_fields = ("created_at", "updated_at")