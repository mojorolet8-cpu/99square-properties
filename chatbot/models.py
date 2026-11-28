import uuid
from django.db import models

class FAQ(models.Model):
    CATEGORY_CHOICES = [
        ('general', 'General Inquiries'),
        ('buying', 'Buying Plots & Registration'),
        ('selling', 'Listing & Selling Land'),
        ('legal', 'Title, Approvals & RERA'),
        ('visiting', 'Site Visits & Appointments'),
        ('pricing', 'Pricing & Payments'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.CharField(max_length=300)
    answer = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='general')
    keywords = models.CharField(max_length=255, blank=True, help_text="Comma-separated keywords for instant search matching")
    is_published = models.BooleanField(default=True, db_index=True)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'question']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class ChatbotInteraction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.CharField(max_length=100, db_index=True)
    user_query = models.TextField()
    bot_reply = models.TextField()
    matched_faq = models.ForeignKey(FAQ, on_delete=models.SET_NULL, null=True, blank=True)
    is_fallback = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Chat [{self.session_id[:8]}] - {self.user_query[:40]}"
