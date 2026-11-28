from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from decimal import Decimal

from .models import Property, Project, PropertyImage
from enquiries.models import Buyer, Seller, Enquiry
from blog.models import BlogPost
from chatbot.models import FAQ
from services.email_service import EmailAutomationService
from subscribers.models import EmailSubscriber

def home(request):
    """
    Home page matching Screen 1 in design layout.
    Features:
    - Hero with real backend search bar (Location, Plot Size, Budget)
    - Trust / benefit strip (RERA, Clear Title, Developed Infrastructure, High Growth Potential, Green & Well-Planned)
    - Featured Land Plots from database (3-8 live listings)
    - Projects / Layouts preview
    - Why Choose Us
    - Buyer / Seller enquiry CTA
    """
    featured_plots = Property.objects.filter(status='available', featured=True)[:6]
    if not featured_plots.exists():
        featured_plots = Property.objects.filter(status='available')[:6]

    projects = Project.objects.all()[:3]
    recent_blogs = BlogPost.objects.filter(is_published=True)[:3]
    faqs = FAQ.objects.filter(is_published=True)[:4]

    # Distinct locations for search dropdown
    locations = Property.objects.filter(status='available').values_list('locality', flat=True).distinct()

    context = {
        'featured_plots': featured_plots,
        'projects': projects,
        'recent_blogs': recent_blogs,
        'faqs': faqs,
        'locations': list(set(locations)),
    }
    return render(request, 'pages/home.html', context)


def plots_list(request):
    """
    Plots & Sites listing page matching Screen 2.
    Features multi-faceted filter sidebar:
    - Location checkboxes with counts
    - Plot Size checkboxes (<3 Cents, 3-6 Cents, 6-10 Cents, >10 Cents)
    - Budget checkboxes (< ₹20 Lakhs, ₹20-40 Lakhs, ₹40-60 Lakhs, > ₹60 Lakhs)
    - Sort By (Latest, Price: Low to High, Price: High to Low, Area)
    - Pagination
    """
    qs = Property.objects.filter(status='available')

    # Selected filter values
    selected_locations = request.GET.getlist('location')
    selected_sizes = request.GET.getlist('size')
    selected_budgets = request.GET.getlist('budget')
    sort = request.GET.get('sort', 'latest')
    keyword = request.GET.get('q', '').strip()

    # Keyword search
    if keyword:
        qs = qs.filter(Q(title__icontains=keyword) | Q(location__icontains=keyword) | Q(description__icontains=keyword))

    # Location filter
    if selected_locations:
        loc_q = Q()
        for loc in selected_locations:
            loc_q |= Q(location__icontains=loc) | Q(locality__icontains=loc)
        qs = qs.filter(loc_q)

    # Size filter
    if selected_sizes:
        size_q = Q()
        for sz in selected_sizes:
            if sz == 'under_3':
                size_q |= Q(area__lt=3)
            elif sz == '3_to_6':
                size_q |= Q(area__gte=3, area__lte=6)
            elif sz == '6_to_10':
                size_q |= Q(area__gt=6, area__lte=10)
            elif sz == 'above_10':
                size_q |= Q(area__gt=10)
        qs = qs.filter(size_q)

    # Budget filter
    if selected_budgets:
        budget_q = Q()
        for b in selected_budgets:
            if b == 'under_20':
                budget_q |= Q(price_inr__lt=2000000)
            elif b == '20_to_40':
                budget_q |= Q(price_inr__gte=2000000, price_inr__lte=4000000)
            elif b == '40_to_60':
                budget_q |= Q(price_inr__gt=4000000, price_inr__lte=6000000)
            elif b == 'above_60':
                budget_q |= Q(price_inr__gt=6000000)
        qs = qs.filter(budget_q)

    # Sorting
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

    # Calculate facet counts from all available
    all_available = Property.objects.filter(status='available')
    loc_counts = {
        'Manipal': all_available.filter(location__icontains='Manipal').count(),
        'Udupi': all_available.filter(location__icontains='Udupi').count(),
        'Brahmavar': all_available.filter(location__icontains='Brahmavar').count(),
        'Karkala': all_available.filter(location__icontains='Karkala').count(),
        'Saligrama': all_available.filter(location__icontains='Saligrama').count(),
    }

    paginator = Paginator(qs, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'properties': page_obj,
        'total_found': qs.count(),
        'loc_counts': loc_counts,
        'selected_locations': selected_locations,
        'selected_sizes': selected_sizes,
        'selected_budgets': selected_budgets,
        'sort': sort,
        'keyword': keyword,
    }
    return render(request, 'pages/plots_list.html', context)


def property_detail(request, slug):
    """
    Property Detail page matching Screen 3 in design layout.
    Features:
    - Breadcrumbs (Home > Plots & Sites > Property Title)
    - Image gallery with main photo and thumbnails
    - Quick specs bar (Plot Size, Facing, Property Type, Status, Road Width)
    - Overview, Location, Amenities, Approvals/Documents tabs
    - Key Highlights bullet list
    - Sticky Buyer Enquiry Card pre-filled with this property
    - Similar / related plots
    """
    property_obj = get_object_or_404(Property, slug=slug)
    images = property_obj.images.all()
    documents = property_obj.documents.all()
    similar_plots = Property.objects.filter(
        status='available'
    ).exclude(pk=property_obj.pk).filter(
        Q(locality=property_obj.locality) | Q(property_type=property_obj.property_type)
    )[:3]

    context = {
        'property': property_obj,
        'images': images,
        'documents': documents,
        'similar_plots': similar_plots,
    }
    return render(request, 'pages/property_detail.html', context)


def projects_list(request):
    """
    Projects page matching Screen 4.
    Displays curated plotted communities and layouts.
    """
    projects = Project.objects.all()
    context = {
        'projects': projects,
    }
    return render(request, 'pages/projects_list.html', context)


def project_detail(request, slug):
    """
    Individual layout detail page showing project specifications and its plotted inventory.
    """
    project = get_object_or_404(Project, slug=slug)
    plots = project.properties.filter(status='available')
    context = {
        'project': project,
        'plots': plots,
    }
    return render(request, 'pages/project_detail.html', context)


def buy_enquiry(request):
    """
    Buyer Enquiry page matching Screen 5.
    Contains value propositions, dedicated Buyer Form, and marketing opt-in checkbox.
    """
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        location = request.POST.get('preferred_location', '').strip()
        budget = request.POST.get('budget', '').strip()
        plot_size = request.POST.get('plot_size', '').strip()
        purpose = request.POST.get('purpose', 'home_construction')
        message = request.POST.get('message', '').strip()
        consent_marketing = request.POST.get('consent_marketing') in ['on', 'true', '1']

        # Server validation
        if len(full_name) < 2:
            messages.error(request, "Please enter your full name (at least 2 characters).")
            return render(request, 'pages/buy_enquiry.html', {'post_data': request.POST})

        if not email or '@' not in email:
            messages.error(request, "Please enter a valid email address.")
            return render(request, 'pages/buy_enquiry.html', {'post_data': request.POST})

        if not phone or len(phone) < 8:
            messages.error(request, "Please enter a valid phone number with country code.")
            return render(request, 'pages/buy_enquiry.html', {'post_data': request.POST})

        buyer, _ = Buyer.objects.get_or_create(
            email=email,
            defaults={
                'full_name': full_name,
                'phone': phone,
                'preferred_location': location,
                'budget_range': budget,
                'plot_size': plot_size,
                'purpose': purpose
            }
        )

        enquiry = Enquiry.objects.create(
            enquiry_type='buyer',
            buyer=buyer,
            name=full_name,
            email=email,
            phone=phone,
            location=location,
            budget=budget,
            plot_size=plot_size,
            message=message,
            source='buyer_page',
            status='new',
            consent_marketing=consent_marketing
        )

        # Handle optional double opt-in subscription
        if consent_marketing:
            sub, created = EmailSubscriber.objects.get_or_create(
                email=email,
                defaults={'consent_source': 'buyer_form_checkbox', 'status': 'pending'}
            )
            if created or sub.status == 'pending':
                EmailAutomationService.send_subscription_confirmation(sub)

        # Send emails
        EmailAutomationService.send_buyer_acknowledgement(enquiry)
        EmailAutomationService.send_admin_alert(enquiry)

        messages.success(request, "Thank you! Your buyer enquiry has been registered. An advisor will contact you within 24 business hours.")
        return redirect('buy_enquiry')

    return render(request, 'pages/buy_enquiry.html')


def sell_enquiry(request):
    """
    Seller Enquiry page matching Screen 6.
    Allows landowners to submit plots for review.
    Enforces ownership declaration, document validation, and notes mandatory admin review.
    """
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        property_location = request.POST.get('property_location', '').strip()
        land_type = request.POST.get('land_type', 'residential_plot')
        area_val = request.POST.get('area', '').strip()
        area_unit = request.POST.get('area_unit', 'cents')
        expected_price = request.POST.get('expected_price', '').strip()
        ownership_declaration = request.POST.get('ownership_declaration') in ['on', 'true', '1']
        privacy_ack = request.POST.get('privacy_acknowledgement') in ['on', 'true', '1']
        details = request.POST.get('details', '').strip()

        if len(full_name) < 2 or not email or not phone:
            messages.error(request, "Please fill in all mandatory contact fields.")
            return render(request, 'pages/sell_enquiry.html', {'post_data': request.POST})

        if not property_location or not area_val:
            messages.error(request, "Property location and plot area are required.")
            return render(request, 'pages/sell_enquiry.html', {'post_data': request.POST})

        if not ownership_declaration:
            messages.error(request, "You must check the ownership / authority self-declaration.")
            return render(request, 'pages/sell_enquiry.html', {'post_data': request.POST})

        try:
            num_area = Decimal(area_val)
        except Exception:
            messages.error(request, "Please enter a valid numeric value for plot area.")
            return render(request, 'pages/sell_enquiry.html', {'post_data': request.POST})

        num_price = None
        if expected_price:
            try:
                num_price = Decimal(expected_price.replace(',', ''))
            except:
                pass

        doc_file = request.FILES.get('document_file')
        if doc_file and doc_file.size > 10 * 1024 * 1024:
            messages.error(request, "Uploaded file must be smaller than 10MB.")
            return render(request, 'pages/sell_enquiry.html', {'post_data': request.POST})

        seller = Seller.objects.create(
            full_name=full_name,
            email=email,
            phone=phone,
            property_location=property_location,
            land_type=land_type,
            area=num_area,
            area_unit=area_unit,
            expected_price=num_price,
            ownership_declaration=ownership_declaration,
            document_file=doc_file
        )

        enquiry = Enquiry.objects.create(
            enquiry_type='seller',
            seller=seller,
            name=full_name,
            email=email,
            phone=phone,
            location=property_location,
            budget=f"₹ {num_price:,.0f}" if num_price else "Open to offers",
            plot_size=f"{num_area} {area_unit}",
            message=details,
            source='seller_page',
            status='new',
            consent_marketing=False
        )

        # Send emails
        EmailAutomationService.send_seller_acknowledgement(enquiry)
        EmailAutomationService.send_admin_alert(enquiry)

        messages.success(request, "Your land details have been received. Our title verification desk will review documents and connect with you shortly.")
        return redirect('sell_enquiry')

    return render(request, 'pages/sell_enquiry.html')


def invest(request):
    """
    Invest page matching Screen 7.
    Showcases long-term value, appreciation trends, and advisory consultation form.
    """
    return render(request, 'pages/invest.html')


def about(request):
    """
    About Us page matching Screen 8.
    Displays verified business profile, stats counters, company mission, and verification protocols.
    """
    return render(request, 'pages/about.html')


def contact(request):
    """
    Contact Us page matching Screen 9.
    Shows office location in Udupi, verified phone/email, and inquiry form.
    """
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        message = request.POST.get('message', '').strip()

        if len(name) < 2 or not email or not phone:
            messages.error(request, "Please enter your name, email, and phone number.")
            return render(request, 'pages/contact.html', {'post_data': request.POST})

        enquiry = Enquiry.objects.create(
            enquiry_type='general',
            name=name,
            email=email,
            phone=phone,
            message=message,
            source='contact_page',
            status='new'
        )

        EmailAutomationService.send_buyer_acknowledgement(enquiry)
        EmailAutomationService.send_admin_alert(enquiry)

        messages.success(request, "Thank you! We have received your message and will respond shortly.")
        return redirect('contact')

    return render(request, 'pages/contact.html')


def blog_list(request):
    """
    Blog & Insights page matching Screen 10.
    """
    posts = BlogPost.objects.filter(is_published=True)
    return render(request, 'pages/blog_list.html', {'posts': posts})


def blog_detail(request, slug):
    """
    Blog post reading page.
    """
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    recent_posts = BlogPost.objects.filter(is_published=True).exclude(pk=post.pk)[:3]
    return render(request, 'pages/blog_detail.html', {'post': post, 'recent_posts': recent_posts})


def subscription_success(request):
    return render(request, 'pages/subscription_status.html', {
        'status_type': 'confirmed',
        'title': 'Email Confirmed & Alerts Activated!',
        'message': 'Thank you! You will now receive notifications whenever new verified plots and land layouts are published on 99SquareProperties.'
    })


def unsubscribed_page(request):
    return render(request, 'pages/subscription_status.html', {
        'status_type': 'unsubscribed',
        'title': 'You Have Been Unsubscribed',
        'message': 'You have been successfully removed from property alert emails. You can re-subscribe anytime from the website footer.'
    })
