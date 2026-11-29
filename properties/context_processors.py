from django.conf import settings
from properties.models import Property, Project

def global_site_settings(request):
    """
    Supplies consistent brand info, contact numbers, and navigation metrics
    to all templates across the site.
    """
    try:
        active_props = Property.objects.filter(status='available').count()
        total_projs = Project.objects.count()
    except Exception:
        active_props = 0
        total_projs = 0

    return {
        'COMPANY_NAME': getattr(settings, 'COMPANY_NAME', '99 Square Properties'),
        'COMPANY_PHONE': getattr(settings, 'COMPANY_PHONE', '08884980222'),
        'COMPANY_EMAIL': getattr(settings, 'COMPANY_EMAIL', 'enquiry@99squareproperties.com'),
        'COMPANY_ADDRESS': getattr(settings, 'COMPANY_ADDRESS', 'Near Nayara Petrol Bunk, Byrohalli Road, Ramohalli, Kengeri Hobli, Bengaluru, Karnataka - 560074'),
        'COMPANY_MAPS_URL': getattr(settings, 'COMPANY_MAPS_URL', 'https://maps.app.goo.gl/hGau31pXvjp1NKp7A'),
        'COMPANY_RERA': getattr(settings, 'COMPANY_RERA', 'PRM/KA/RERA/1251/310/PR/241126/006421'),
        'SITE_URL': getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000'),
        'TOTAL_ACTIVE_PROPERTIES': active_props,
        'TOTAL_PROJECTS': total_projs,
    }
