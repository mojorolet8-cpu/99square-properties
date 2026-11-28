from django.contrib import admin
from .models import Buyer, Seller, Enquiry, FollowUp

class FollowUpInline(admin.TabularInline):
    model = FollowUp
    extra = 1

@admin.register(Buyer)
class BuyerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'preferred_location', 'budget_range', 'purpose', 'created_at')
    search_fields = ('full_name', 'email', 'phone', 'preferred_location')
    list_filter = ('purpose', 'preferred_location')

@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'property_location', 'land_type', 'area', 'area_unit', 'expected_price', 'ownership_declaration', 'created_at')
    search_fields = ('full_name', 'email', 'phone', 'property_location')
    list_filter = ('land_type', 'ownership_declaration')

@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'enquiry_type', 'email', 'phone', 'location', 'property', 'status', 'created_at')
    list_filter = ('enquiry_type', 'status', 'created_at')
    search_fields = ('name', 'email', 'phone', 'location', 'message')
    inlines = [FollowUpInline]
    actions = ['mark_as_contacted', 'mark_as_qualified', 'mark_as_site_visit', 'mark_as_converted']

    def mark_as_contacted(self, request, queryset):
        queryset.update(status='contacted')
    mark_as_contacted.short_description = "Status -> Contacted"

    def mark_as_qualified(self, request, queryset):
        queryset.update(status='qualified')
    mark_as_qualified.short_description = "Status -> Qualified"

    def mark_as_site_visit(self, request, queryset):
        queryset.update(status='site_visit')
    mark_as_site_visit.short_description = "Status -> Site Visit"

    def mark_as_converted(self, request, queryset):
        queryset.update(status='converted')
    mark_as_converted.short_description = "Status -> Converted (Closed)"

@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ('enquiry', 'admin_user', 'due_at', 'completed_at', 'created_at')
    list_filter = ('completed_at', 'due_at')
