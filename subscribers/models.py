import uuid
import secrets
from django.db import models
from django.utils import timezone
from properties.models import Property

class EmailSubscriber(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Confirmation'),
        ('active', 'Active (Verified)'),
        ('unsubscribed', 'Unsubscribed'),
        ('bounced', 'Bounced'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    confirmation_token = models.CharField(max_length=64, unique=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    consent_at = models.DateTimeField(auto_now_add=True)
    consent_source = models.CharField(max_length=100, default='buyer_form_checkbox')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} ({self.status})"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        if not self.confirmation_token:
            self.confirmation_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    def mark_verified(self):
        self.status = 'active'
        self.verified_at = timezone.now()
        # Rotate token after confirmation to prevent re-use
        self.confirmation_token = secrets.token_urlsafe(32)
        self.save()

    def mark_unsubscribed(self):
        self.status = 'unsubscribed'
        self.save()


class EmailCampaign(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('queued', 'Queued'),
        ('sending', 'Sending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True)
    content_html = models.TextField()
    content_text = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    total_recipients = models.IntegerField(default=0)
    successful_sends = models.IntegerField(default=0)
    failed_sends = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Campaign: {self.title} ({self.status})"


class EmailEvent(models.Model):
    EVENT_CHOICES = [
        ('confirmation_sent', 'Confirmation Sent'),
        ('confirmed', 'Subscription Confirmed'),
        ('campaign_sent', 'Campaign Sent'),
        ('unsubscribed', 'Unsubscribed'),
        ('bounced', 'Bounced'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subscriber = models.ForeignKey(EmailSubscriber, on_delete=models.CASCADE, related_name='events')
    campaign = models.ForeignKey(EmailCampaign, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    event_type = models.CharField(max_length=30, choices=EVENT_CHOICES)
    provider_message_id = models.CharField(max_length=255, blank=True)
    delivery_status = models.CharField(max_length=100, default='delivered')
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.event_type} - {self.subscriber.email}"
