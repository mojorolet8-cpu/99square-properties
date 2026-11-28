from django.contrib import admin
from .models import FAQ, ChatbotInteraction

@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'is_published', 'sort_order', 'updated_at')
    list_filter = ('category', 'is_published')
    search_fields = ('question', 'answer', 'keywords')
    list_editable = ('sort_order', 'is_published')

@admin.register(ChatbotInteraction)
class ChatbotInteractionAdmin(admin.ModelAdmin):
    list_display = ('session_id', 'user_query', 'is_fallback', 'created_at')
    list_filter = ('is_fallback', 'created_at')
    search_fields = ('user_query', 'bot_reply', 'session_id')
