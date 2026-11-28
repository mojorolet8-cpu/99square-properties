import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100) # e.g. "Property Created", "Status Changed", "Enquiry Updated"
    entity_type = models.CharField(max_length=50) # "Property", "Enquiry", "Subscriber"
    entity_id = models.CharField(max_length=100)
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        user_name = self.admin_user.username if self.admin_user else "System"
        return f"[{self.created_at.strftime('%Y-%m-%d %H:%M')}] {user_name}: {self.action} on {self.entity_type} ({self.entity_id})"
