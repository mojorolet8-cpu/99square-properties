from django.contrib import admin
from .models import Project, Property, PropertyImage, PropertyDocument

class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ('image_url', 'image_file', 'alt_text', 'sort_order', 'is_cover')

class PropertyDocumentInline(admin.TabularInline):
    model = PropertyDocument
    extra = 1
    fields = ('title', 'document_type', 'verified_by', 'is_verified')

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'status', 'total_plots', 'available_plots', 'created_at')
    list_filter = ('status', 'location')
    search_fields = ('name', 'location', 'description')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'location', 'property_type', 'area', 'area_unit', 'price_inr', 'status', 'featured', 'created_at')
    list_filter = ('status', 'featured', 'property_type', 'locality', 'facing')
    search_fields = ('title', 'location', 'locality', 'district', 'description')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [PropertyImageInline, PropertyDocumentInline]
    actions = ['mark_as_available', 'mark_as_sold', 'mark_as_on_hold', 'mark_as_featured']

    def mark_as_available(self, request, queryset):
        queryset.update(status='available')
    mark_as_available.short_description = "Mark selected as Published / Available"

    def mark_as_sold(self, request, queryset):
        queryset.update(status='sold')
    mark_as_sold.short_description = "Mark selected as Sold"

    def mark_as_on_hold(self, request, queryset):
        queryset.update(status='on_hold')
    mark_as_on_hold.short_description = "Mark selected as On Hold"

    def mark_as_featured(self, request, queryset):
        queryset.update(featured=True)
    mark_as_featured.short_description = "Mark selected as Featured"

@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ('property_obj', 'alt_text', 'sort_order', 'is_cover', 'created_at')
    list_filter = ('is_cover',)

@admin.register(PropertyDocument)
class PropertyDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'property_obj', 'document_type', 'verified_by', 'is_verified')
    list_filter = ('is_verified', 'document_type')
