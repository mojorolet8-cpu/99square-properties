import json
import re
from decimal import Decimal
from django.http import JsonResponse, HttpResponseRedirect
from django.views.decorators.csrf import csrf_exempt
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from django.contrib.auth.decorators import login_required

from properties.models import Property, Project, PropertyImage
from enquiries.models import Buyer, Seller, Enquiry
from subscribers.models import EmailSubscriber, EmailEvent
from chatbot.services import ChatbotService
from services.email_service import EmailAutomationService
from dashboard.models import AuditLog

def json_ok(data=None, message="Success"):
    resp = {'ok': True, 'message': message}
    if data is not None:
        resp['data'] = data
    return JsonResponse(resp, status=200)

def json_error(error_message, status=400):
    return JsonResponse({'ok': False, 'error': error_message}, status=status)

def validate_phone_number(phone):
    if not phone:
        return False
    digits = re.sub(r'\D', '', phone)
    return len(digits) >= 8 and len(digits) <= 15

# ==========================================================
# 1. Properties API
# ==========================================================

def api_properties_list(request):
    """
    GET /api/properties
    Public published listings filterable by location, budget, area, sort, page.
    """
    qs = Property.objects.filter(status='available')

    # Location filter
    loc = request.GET.get('location', '').strip()
    if loc:
        qs = qs.filter(Q(location__icontains=loc) | Q(locality__icontains=loc))

    # Project filter
    proj_slug = request.GET.get('project', '').strip()
    if proj_slug:
        qs = qs.filter(project__slug=proj_slug)

    # Budget filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        try:
            qs = qs.filter(price_inr__gte=Decimal(min_price))
        except:
            pass
    if max_price:
        try:
            qs = qs.filter(price_inr__lte=Decimal(max_price))
        except:
            pass

    # Area filter
    min_area = request.GET.get('min_area')
    max_area = request.GET.get('max_area')
    if min_area:
        try:
            qs = qs.filter(area__gte=Decimal(min_area))
        except:
            pass
    if max_area:
        try:
            qs = qs.filter(area__lte=Decimal(max_area))
        except:
            pass

    # Property Type
    ptype = request.GET.get('type')
    if ptype:
        qs = qs.filter(property_type=ptype)

    # Sorting
    sort = request.GET.get('sort', 'latest')
    if sort == 'price_low':
        qs = qs.order_by('price_inr')
    elif sort == 'price_high':
        qs = qs.order_by('-price_inr')
    elif sort == 'area_low':
        qs = qs.order_by('area')
    elif sort == 'area_high':
        qs = qs.order_by('-area')
    else:
        qs = qs.order_by('-featured', '-created_at')

    # Pagination
    page_number = request.GET.get('page', 1)
    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(page_number)

    data = []
    for p in page_obj:
        data.append({
            'id': str(p.id),
            'title': p.title,
            'slug': p.slug,
            'location': p.location,
            'area': float(p.area),
            'area_unit': p.area_unit,
            'formatted_area': p.formatted_area,
            'price_inr': float(p.price_inr),
            'formatted_price': p.formatted_price,
            'facing': p.facing,
            'road_width': p.road_width,
            'property_type': p.get_property_type_display(),
            'cover_image_url': p.cover_image_url,
            'status': p.status,
            'featured': p.featured,
            'url': p.get_absolute_url(),
        })

    return json_ok({
        'total': paginator.count,
        'num_pages': paginator.num_pages,
        'current_page': page_obj.number,
        'properties': data
    })

def api_property_detail(request, slug):
    """
    GET /api/properties/:slug
    """
    try:
        p = Property.objects.get(slug=slug, status='available')
    except Property.DoesNotExist:
        return json_error("Property listing not found or unavailable.", status=404)

    images = [img.get_url for img in p.images.all()]
    if not images and p.cover_image_url:
        images = [p.cover_image_url]

    return json_ok({
        'id': str(p.id),
        'title': p.title,
        'slug': p.slug,
        'location': p.location,
        'locality': p.locality,
        'district': p.district,
        'area': float(p.area),
        'area_unit': p.area_unit,
        'formatted_area': p.formatted_area,
        'price_inr': float(p.price_inr),
        'formatted_price': p.formatted_price,
        'facing': p.facing,
        'road_width': p.road_width,
        'description': p.description,
        'features': p.features,
        'highlights': p.highlights,
        'approval_status': p.approval_status,
        'rera_number': p.rera_number,
        'status': p.status,
        'images': images,
        'map_latitude': float(p.map_latitude) if p.map_latitude else None,
        'map_longitude': float(p.map_longitude) if p.map_longitude else None,
    })

# ==========================================================
# 2. Buyer & Seller Enquiry Endpoints
# ==========================================================

@csrf_exempt
def api_enquiry_buyer(request):
    """
    POST /api/enquiries/buyer
    Validates buyer submission, saves Buyer + Enquiry, sends email acknowledgement and admin alert.
    """
    if request.method != 'POST':
        return json_error("Method not allowed. Use POST.", status=405)

    # Support JSON payload or Form data
    if request.content_type == 'application/json':
        try:
            body = json.loads(request.body)
        except Exception:
            return json_error("Invalid JSON format.")
    else:
        body = request.POST

    full_name = (body.get('full_name') or '').strip()
    email = (body.get('email') or '').strip().lower()
    phone = (body.get('phone') or '').strip()
    preferred_location = (body.get('preferred_location') or '').strip()
    budget_range = (body.get('budget') or body.get('budget_range') or '').strip()
    plot_size = (body.get('plot_size') or '').strip()
    purpose = (body.get('purpose') or 'home_construction').strip()
    message = (body.get('message') or '').strip()
    property_id = body.get('property_id')
    consent_marketing = body.get('consent_marketing') in [True, 'true', '1', 'on']

    # Server-side Validations
    if len(full_name) < 2 or len(full_name) > 100:
        return json_error("Please enter a valid full name (2 to 100 characters).")

    try:
        validate_email(email)
    except ValidationError:
        return json_error("Please enter a valid email address.")

    if not validate_phone_number(phone):
        return json_error("Please enter a valid phone number (minimum 8 digits, e.g. +91 98765 43210).")

    if not preferred_location:
        return json_error("Preferred location is required.")

    if not budget_range:
        return json_error("Budget range is required.")

    # Property resolution if submitted from property detail page
    prop_obj = None
    if property_id:
        try:
            prop_obj = Property.objects.filter(Q(id=property_id) | Q(slug=property_id)).first()
        except:
            pass

    # Save Buyer record
    buyer, _ = Buyer.objects.get_or_create(
        email=email,
        defaults={
            'full_name': full_name,
            'phone': phone,
            'preferred_location': preferred_location,
            'budget_range': budget_range,
            'plot_size': plot_size,
            'purpose': purpose if purpose in dict(Buyer.PURPOSE_CHOICES) else 'home_construction'
        }
    )

    # Save Enquiry record
    enquiry = Enquiry.objects.create(
        enquiry_type='buyer',
        buyer=buyer,
        property=prop_obj,
        name=full_name,
        email=email,
        phone=phone,
        location=preferred_location,
        budget=budget_range,
        plot_size=plot_size,
        message=message,
        source='property_page' if prop_obj else 'buyer_page',
        status='new',
        consent_marketing=consent_marketing
    )

    # Handle Double Opt-In marketing consent if explicitly checked
    if consent_marketing:
        sub, sub_created = EmailSubscriber.objects.get_or_create(
            email=email,
            defaults={'consent_source': 'buyer_enquiry_optin', 'status': 'pending'}
        )
        if sub_created or sub.status == 'pending':
            EmailAutomationService.send_subscription_confirmation(sub)

    # Trigger transactional acknowledgement & admin alert (saved before emailing)
    EmailAutomationService.send_buyer_acknowledgement(enquiry)
    EmailAutomationService.send_admin_alert(enquiry)

    return json_ok({
        'enquiry_id': str(enquiry.id),
        'name': enquiry.name,
        'message': "Thank you! Your enquiry has been received. Our property advisor will reach out shortly."
    })

@csrf_exempt
def api_enquiry_seller(request):
    """
    POST /api/enquiries/seller
    Validates seller submission, saves Seller + Enquiry, handles document uploads, sends email acknowledgement and admin alert.
    Never auto-publishes. Mandatory admin review.
    """
    if request.method != 'POST':
        return json_error("Method not allowed. Use POST.", status=405)

    if request.content_type == 'application/json':
        try:
            body = json.loads(request.body)
        except Exception:
            return json_error("Invalid JSON format.")
    else:
        body = request.POST

    full_name = (body.get('full_name') or '').strip()
    email = (body.get('email') or '').strip().lower()
    phone = (body.get('phone') or '').strip()
    property_location = (body.get('property_location') or '').strip()
    land_type = (body.get('land_type') or 'residential_plot').strip()
    area_str = (body.get('area') or '').strip()
    area_unit = (body.get('area_unit') or 'cents').strip()
    expected_price_str = (body.get('expected_price') or '').strip()
    ownership_declaration = body.get('ownership_declaration') in [True, 'true', '1', 'on']
    privacy_ack = body.get('privacy_acknowledgement') in [True, 'true', '1', 'on']
    details = (body.get('message') or body.get('property_details') or '').strip()

    if len(full_name) < 2:
        return json_error("Please enter a valid full name.")

    try:
        validate_email(email)
    except ValidationError:
        return json_error("Please enter a valid email address.")

    if not validate_phone_number(phone):
        return json_error("Please enter a valid phone number with country code.")

    if not property_location:
        return json_error("Property location (Locality, District, State) is required.")

    if not area_str:
        return json_error("Plot area is required.")

    try:
        area_val = Decimal(re.sub(r'[^\d.]', '', area_str))
        if area_val <= 0:
            raise ValueError
    except Exception:
        return json_error("Please enter a valid numeric plot area.")

    expected_price = None
    if expected_price_str:
        try:
            expected_price = Decimal(re.sub(r'[^\d.]', '', expected_price_str))
        except:
            pass

    if not ownership_declaration:
        return json_error("You must confirm the ownership/authority self-declaration.")

    # Handle document upload if provided
    uploaded_file = request.FILES.get('document_file') or request.FILES.get('property_document')
    if uploaded_file:
        allowed_exts = ['.pdf', '.jpg', '.jpeg', '.png']
        ext = '.' + uploaded_file.name.split('.')[-1].lower() if '.' in uploaded_file.name else ''
        if ext not in allowed_exts:
            return json_error("Unsupported file type. Allowed formats: PDF, JPG, PNG.")
        if uploaded_file.size > 10 * 1024 * 1024:
            return json_error("File size exceeds 10MB limit.")

    # Save Seller record
    seller = Seller.objects.create(
        full_name=full_name,
        email=email,
        phone=phone,
        property_location=property_location,
        land_type=land_type if land_type in dict(Seller.LAND_TYPE_CHOICES) else 'residential_plot',
        area=area_val,
        area_unit=area_unit,
        expected_price=expected_price,
        ownership_declaration=ownership_declaration,
        document_file=uploaded_file
    )

    # Save Enquiry record
    enquiry = Enquiry.objects.create(
        enquiry_type='seller',
        seller=seller,
        name=full_name,
        email=email,
        phone=phone,
        location=property_location,
        budget=f"₹ {expected_price:,.0f}" if expected_price else "Negotiable",
        plot_size=f"{area_val} {area_unit}",
        message=details,
        source='seller_page',
        status='new',
        consent_marketing=False
    )

    # Trigger acknowledgements
    EmailAutomationService.send_seller_acknowledgement(enquiry)
    EmailAutomationService.send_admin_alert(enquiry)

    return json_ok({
        'enquiry_id': str(enquiry.id),
        'message': "Your land submission has been received. Our acquisitions desk will review title documents and contact you within 24-48 business hours."
    })

# ==========================================================
# 3. Subscriptions (Double Opt-In & Unsubscribe)
# ==========================================================

@csrf_exempt
def api_subscriptions(request):
    """
    POST /api/subscriptions
    Registers a new email subscriber as PENDING and sends a single-use verification link.
    """
    if request.method != 'POST':
        return json_error("Method not allowed.", status=405)

    if request.content_type == 'application/json':
        try:
            body = json.loads(request.body)
        except Exception:
            return json_error("Invalid JSON format.")
    else:
        body = request.POST

    email = (body.get('email') or '').strip().lower()

    try:
        validate_email(email)
    except ValidationError:
        return json_error("Please enter a valid email address.")

    subscriber, created = EmailSubscriber.objects.get_or_create(
        email=email,
        defaults={'status': 'pending', 'consent_source': 'newsletter_footer'}
    )

    if not created and subscriber.status == 'active':
        return json_ok(message="You are already an active subscriber to 99SquareProperties property alerts!")

    # If pending or re-subscribing, send confirmation email
    subscriber.status = 'pending'
    subscriber.save()
    EmailAutomationService.send_subscription_confirmation(subscriber)

    return json_ok(message="A confirmation email has been sent. Please click the link inside to activate alerts.")

def api_subscription_confirm(request):
    """
    GET /api/subscriptions/confirm?token=...
    Activates subscriber using single-use expiring token.
    """
    token = request.GET.get('token', '').strip()
    if not token:
        return json_error("Confirmation token is missing.")

    try:
        subscriber = EmailSubscriber.objects.get(confirmation_token=token)
    except EmailSubscriber.DoesNotExist:
        return json_error("Invalid or expired confirmation link.", status=404)

    subscriber.mark_verified()
    EmailEvent.objects.create(
        subscriber=subscriber,
        event_type='confirmed',
        delivery_status='confirmed'
    )

    # Redirect to confirmation success landing or return JSON
    if request.headers.get('accept', '').find('text/html') != -1:
        return HttpResponseRedirect('/subscription-success/')
    return json_ok(message="Thank you! Your email has been verified. You will now receive verified plot updates.")

def api_subscription_unsubscribe(request):
    """
    GET /api/subscriptions/unsubscribe?token=...
    Safely unsubscribes the user.
    """
    token = request.GET.get('token', '').strip()
    if not token:
        return json_error("Unsubscribe token is missing.")

    try:
        subscriber = EmailSubscriber.objects.get(confirmation_token=token)
    except EmailSubscriber.DoesNotExist:
        return json_error("Subscriber not found.", status=404)

    subscriber.mark_unsubscribed()
    EmailEvent.objects.create(
        subscriber=subscriber,
        event_type='unsubscribed',
        delivery_status='unsubscribed'
    )

    if request.headers.get('accept', '').find('text/html') != -1:
        return HttpResponseRedirect('/unsubscribed/')
    return json_ok(message="You have been safely unsubscribed from 99SquareProperties alerts.")

# ==========================================================
# 4. Chatbot API
# ==========================================================

@csrf_exempt
def api_chat(request):
    """
    POST /api/chat
    Answers approved FAQ/property questions. Fallback if uncertain.
    """
    if request.method != 'POST':
        return json_error("Method not allowed. Use POST.", status=405)

    if request.content_type == 'application/json':
        try:
            body = json.loads(request.body)
        except Exception:
            return json_error("Invalid JSON format.")
    else:
        body = request.POST

    message = body.get('message', '').strip()
    session_id = body.get('session_id', request.session.session_key or 'guest_session')

    if not message:
        return json_error("Message cannot be empty.")

    result = ChatbotService.process_message(message, session_id=session_id)
    return json_ok(result)

# ==========================================================
# 6. Health Check / Uptime Monitoring API
# ==========================================================

def api_healthz(request):
    """
    GET /healthz or /api/health/
    Lightweight health check endpoint for UptimeRobot / external uptime monitors.
    Returns HTTP 200 with service metadata to keep Render instances awake 24/7.
    """
    return JsonResponse({
        "status": "healthy",
        "service": "99square-properties",
        "monitored_by": "UptimeRobot",
        "timestamp": timezone.now().isoformat()
    }, status=200)


def api_diagnostics(request):
    """
    GET /api/diagnostics/
    Safe runtime diagnostics endpoint to verify database connectivity,
    table existence, and admin account readiness without exposing secrets.
    """
    from django.db import connection
    from django.contrib.auth import get_user_model
    User = get_user_model()

    db_status = "unknown"
    db_error = None
    admin_exists = False
    active_props = 0

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            row = cursor.fetchone()
            db_status = "connected" if row and row[0] == 1 else "unexpected_result"
    except Exception as e:
        db_status = "failed"
        db_error = f"{type(e).__name__}: {str(e)}"

    try:
        admin_user = User.objects.filter(username='admin').first()
        admin_exists = admin_user is not None and admin_user.is_active and admin_user.is_staff
    except Exception as e:
        admin_exists = False

    try:
        active_props = Property.objects.count()
    except Exception:
        active_props = -1

    return JsonResponse({
        "status": "ok" if db_status == "connected" else "database_issue",
        "database_engine": connection.settings_dict.get('ENGINE', 'unknown').split('.')[-1],
        "database_host": connection.settings_dict.get('HOST', 'local'),
        "database_connected": db_status == "connected",
        "database_error": db_error,
        "admin_user_ready": admin_exists,
        "properties_count": active_props,
        "timestamp": timezone.now().isoformat(),
    }, status=200 if db_status == "connected" else 500)

