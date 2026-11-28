from django.contrib import admin
from .models import EmailSubscriber, EmailCampaign, EmailEvent

@admin.register(EmailSubscriber)
class EmailSubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'status', 'verified_at', 'consent_source', 'consent_at')
    list_filter = ('status', 'consent_source')
    search_fields = ('email',)
    actions = ['activate_subscribers', 'unsubscribe_subscribers']

    def activate_subscribers(self, request, queryset):
        queryset.update(status='active')
    activate_subscribers.short_description = "Mark selected as Active"

    def unsubscribe_subscribers(self, request, queryset):
        queryset.update(status='unsubscribed')
    unsubscribe_subscribers.short_description = "Mark selected as Unsubscribed"

@admin.register(EmailCampaign)
class EmailCampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'status', 'total_recipients', 'successful_sends', 'created_at', 'sent_at')
    list_filter = ('status',)
    search_fields = ('title', 'subject')

@admin.register(EmailEvent)
class EmailEventAdmin(admin.ModelAdmin):
    list_display = ('subscriber', 'event_type', 'delivery_status', 'sent_at')
    list_filter = ('event_type', 'delivery_status')
