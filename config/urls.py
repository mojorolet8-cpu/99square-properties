"""
URL configuration for 99SquareProperties project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from django.shortcuts import redirect

from properties import views as prop_views
from dashboard import views as dash_views
from config import api_views

# Custom Django Admin Header & Title
admin.site.site_header = "99 Square Properties Administration"
admin.site.site_title = "99 Square Properties Management"
admin.site.index_title = "Real Estate Administration"

urlpatterns = [
    # Core Django Admin
    path('admin/', admin.site.urls),

    # Public Pages (Header & Navigation strictly restricted to Home, Projects, Buyer Enquiry, Seller Enquiry, About, Contact)
    path('', prop_views.home, name='home'),
    path('projects/', prop_views.projects_list, name='projects_list'),
    path('projects/<slug:slug>/', prop_views.project_detail, name='project_detail'),
    path('buyer-enquiry/', prop_views.buy_enquiry, name='buy_enquiry'),
    path('buy/', prop_views.buy_enquiry),
    path('seller-enquiry/', prop_views.sell_enquiry, name='sell_enquiry'),
    path('sell/', prop_views.sell_enquiry),
    path('about/', prop_views.about, name='about'),
    path('contact/', prop_views.contact, name='contact'),

    # Background handler endpoints (unlinked from public navigation)
    path('plots/', prop_views.plots_list, name='plots_list'),
    path('plots/<slug:slug>/', prop_views.property_detail, name='property_detail'),
    path('invest/', prop_views.invest, name='invest'),
    path('blog/', prop_views.blog_list, name='blog_list'),
    path('blog/<slug:slug>/', prop_views.blog_detail, name='blog_detail'),
    path('subscription-success/', prop_views.subscription_success, name='subscription_success'),
    path('unsubscribed/', prop_views.unsubscribed_page, name='unsubscribed_page'),

    # Custom Admin Dashboard (Replicating all Django Admin capabilities)
    path('dashboard/', dash_views.dashboard_home, name='dashboard_home'),
    path('dashboard/logout/', dash_views.dashboard_logout, name='dashboard_logout'),
    path('dashboard/properties/', dash_views.dashboard_properties, name='dashboard_properties'),
    path('dashboard/properties/new/', dash_views.dashboard_property_create, name='dashboard_property_create'),
    path('dashboard/properties/<uuid:prop_id>/edit/', dash_views.dashboard_property_edit, name='dashboard_property_edit'),
    path('dashboard/properties/<uuid:prop_id>/status/', dash_views.dashboard_property_toggle_status, name='dashboard_property_toggle_status'),
    path('dashboard/properties/<uuid:prop_id>/delete/', dash_views.dashboard_property_delete, name='dashboard_property_delete'),
    path('dashboard/projects/', dash_views.dashboard_projects, name='dashboard_projects'),
    path('dashboard/projects/new/', dash_views.dashboard_project_create, name='dashboard_project_create'),
    path('dashboard/projects/<uuid:project_id>/edit/', dash_views.dashboard_project_edit, name='dashboard_project_edit'),
    path('dashboard/projects/<uuid:project_id>/delete/', dash_views.dashboard_project_delete, name='dashboard_project_delete'),
    path('dashboard/enquiries/', dash_views.dashboard_enquiries, name='dashboard_enquiries'),
    path('dashboard/enquiries/<uuid:enquiry_id>/', dash_views.dashboard_enquiry_detail, name='dashboard_enquiry_detail'),
    path('dashboard/enquiries/<uuid:enquiry_id>/delete/', dash_views.dashboard_enquiry_delete, name='dashboard_enquiry_delete'),
    path('dashboard/blog/', dash_views.dashboard_blog, name='dashboard_blog'),
    path('dashboard/blog/new/', dash_views.dashboard_blog_create, name='dashboard_blog_create'),
    path('dashboard/blog/<uuid:post_id>/edit/', dash_views.dashboard_blog_edit, name='dashboard_blog_edit'),
    path('dashboard/blog/<uuid:post_id>/delete/', dash_views.dashboard_blog_delete, name='dashboard_blog_delete'),
    path('dashboard/subscribers/', dash_views.dashboard_subscribers, name='dashboard_subscribers'),
    path('dashboard/subscribers/<uuid:sub_id>/delete/', dash_views.dashboard_subscriber_delete, name='dashboard_subscriber_delete'),
    path('dashboard/faqs/', dash_views.dashboard_faqs, name='dashboard_faqs'),
    path('dashboard/activity/', dash_views.dashboard_activity, name='dashboard_activity'),

    # Backend REST APIs (Section 8 Technical Specification)
    path('api/properties/', api_views.api_properties_list, name='api_properties_list'),
    path('api/properties/<slug:slug>/', api_views.api_property_detail, name='api_property_detail'),
    path('api/enquiries/buyer/', api_views.api_enquiry_buyer, name='api_enquiry_buyer'),
    path('api/enquiries/seller/', api_views.api_enquiry_seller, name='api_enquiry_seller'),
    path('api/subscriptions/', api_views.api_subscriptions, name='api_subscriptions'),
    path('api/subscriptions/confirm/', api_views.api_subscription_confirm, name='api_subscription_confirm'),
    path('api/subscriptions/unsubscribe/', api_views.api_subscription_unsubscribe, name='api_subscription_unsubscribe'),
    path('api/chat/', api_views.api_chat, name='api_chat'),

    # Health Check / Keep-Alive Monitoring (UptimeRobot, Render Health Check)
    path('healthz', api_views.api_healthz, name='healthz'),
    path('healthz/', api_views.api_healthz),
    path('api/health/', api_views.api_healthz, name='api_health'),
    path('api/diagnostics/', api_views.api_diagnostics, name='api_diagnostics'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

def custom_500(request):
    import sys, traceback
    from django.template import loader
    from django.http import HttpResponseServerError
    exc_type, exc_val, tb = sys.exc_info()
    error_msg = f"{exc_type.__name__ if exc_type else 'Error'}: {exc_val}" if exc_type else "Unexpected Server Exception"
    print(f"[500 ERROR DETECTED] {error_msg}")
    traceback.print_exc()
    try:
        template = loader.get_template('500.html')
        content = template.render({'error_detail': error_msg})
        return HttpResponseServerError(content)
    except Exception as render_err:
        return HttpResponseServerError(f"Server Error (500): {error_msg}")

handler500 = 'config.urls.custom_500'
