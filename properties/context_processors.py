from django.conf import settings
from properties.models import Property, Project

def global_site_settings(request):
    """
    Supplies consistent brand info, contact numbers, and navigation metrics
    to all templates across the site.
    """
    return {
        'COMPANY_NAME': getattr(settings, 'COMPANY_NAME', '99SquareProperties'),
        'COMPANY_PHONE': getattr(settings, 'COMPANY_PHONE', '+91 98765 43210'),
        'COMPANY_EMAIL': getattr(settings, 'COMPANY_EMAIL', 'enquiry@99squareproperties.com'),
        'COMPANY_ADDRESS': getattr(settings, 'COMPANY_ADDRESS', '99Square Tower, Court Road, Udupi, Karnataka - 576101'),
        'COMPANY_RERA': getattr(settings, 'COMPANY_RERA', 'PRM/KA/RERA/1257/334/PR/241126/006421'),
        'SITE_URL': getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000'),
        'TOTAL_ACTIVE_PROPERTIES': Property.objects.filter(status='available').count(),
        'TOTAL_PROJECTS': Project.objects.count(),
    }
