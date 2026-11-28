from django.contrib import admin
from .models import AuditLog

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'entity_type', 'entity_id', 'admin_user', 'created_at')
    list_filter = ('entity_type', 'action', 'created_at')
    search_fields = ('action', 'details', 'entity_id')
    readonly_fields = ('admin_user', 'action', 'entity_type', 'entity_id', 'details', 'ip_address', 'created_at')
