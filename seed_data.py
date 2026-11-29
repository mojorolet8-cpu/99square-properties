import os
import django
import uuid
from decimal import Decimal
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from properties.models import Project, Property, PropertyImage, PropertyDocument
from enquiries.models import Buyer, Seller, Enquiry, FollowUp
from subscribers.models import EmailSubscriber, EmailCampaign
from chatbot.models import FAQ
from blog.models import BlogPost
from dashboard.models import AuditLog

User = get_user_model()

def run_seed():
    print("Starting 99SquareProperties database seeding...")

    # 1. Admin Superuser
    admin_user, created = User.objects.get_or_create(username='admin')
    if created:
        admin_user.email = 'admin@99squareproperties.com'
        admin_user.first_name = 'Super'
        admin_user.last_name = 'Admin'
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password('admin123')
        admin_user.save()
        print("Created Superuser: admin / admin123")
    else:
        print("Superuser admin already exists.")

    # 2. Projects
    projects_data = [
        {
            'name': 'Ramohalli Green Enclave',
            'slug': 'ramohalli-green-enclave',
            'location': 'Byrohalli Road, Ramohalli, Bengaluru',
            'status': 'ongoing',
            'total_plots': 48,
            'available_plots': 16,
            'approvals': 'DC Converted, BMRDA Approved, Clear Titles',
            'cover_image_url': '/static/images/layout_road.jpg',
            'description': 'A premium residential plotted development located on Byrohalli Road near Nayara Petrol Bunk, Ramohalli. Designed with 30ft wide asphalt roads, underground drainage, BESCOM electrical supply, and direct access to Kengeri Satellite Town and Mysore Road.',
            'features': ['30 ft Asphalt Roads', 'BESCOM Electricity Lines & Street Lights', 'Underground Stormwater Drainage', 'Ready for Immediate Construction', 'Clear 30-Year RTC Titles'],
        },
        {
            'name': 'Bheemanakuppe Residency',
            'slug': 'bheemanakuppe-residency',
            'location': 'Bheemanakuppe, Kengeri Hobli, Bengaluru',
            'status': 'ongoing',
            'total_plots': 36,
            'available_plots': 11,
            'approvals': 'DC Converted, Gramathana E-Khata',
            'cover_image_url': '/static/images/brahmavar_nature.jpg',
            'description': 'Peaceful residential layout nestled in the green environs of Bheemanakuppe, minutes from Mysore Road highway and Kengeri Metro Station. Fully demarcated plots with concrete survey stones.',
            'features': ['Concrete Roads & Boundary Stones', 'Borewell & Water Pipeline Network', 'Compound Demarcation', 'Street Lighting', 'Freehold Ownership'],
        },
        {
            'name': 'Kempegowda View Layout',
            'slug': 'kempegowda-view-layout',
            'location': 'Ramohalli-Kengeri Belt, Bengaluru',
            'status': 'ongoing',
            'total_plots': 42,
            'available_plots': 14,
            'approvals': 'Sanctioned Residential Layout, Clear Lineage',
            'cover_image_url': '/static/images/coconut_plot.jpg',
            'description': 'High-appreciation plotted community situated in close proximity to Nadaprabhu Kempegowda Layout (NPKL). Strategic capital growth corridor with easy access to NICE Ring Road and Challaghatta Metro.',
            'features': ['30ft & 40ft Wide Road Corridors', 'Dedicated Utility Lines', 'Clear 30-Year Encumbrance History', 'DGPS Survey Demarcated', 'Bank Loan Support'],
        },
        {
            'name': 'Byrohalli Meadows',
            'slug': 'byrohalli-meadows',
            'location': 'Byrohalli, Kengeri Hobli, Bengaluru',
            'status': 'upcoming',
            'total_plots': 30,
            'available_plots': 20,
            'approvals': 'DC Conversion Complete, Layout Sanction in Progress',
            'cover_image_url': '/static/images/udupi_barkur_land.jpg',
            'description': 'Upcoming residential development offering serene villa sites surrounded by coconut groves, just off the main Byrohalli-Ramohalli road.',
            'features': ['Wide Internal Roads', 'Power Supply & Transformer Infrastructure', 'Individual Water Connections', 'Avenue Plantations', '100% Clear Title Guarantee'],
        },
    ]
            'available_plots': 25,
            'approvals': 'DTCP Approved Layout',
            'cover_image_url': '/static/images/udupi_barkur_land.jpg',
            'description': 'Rapidly appreciating plots along the Karkala-Udupi highway belt. Excellent connectivity, ready for immediate home construction with all civic utilities available.',
            'features': ['Tar Roads with Drainage', 'Transformer & Street Lights', 'Individual Plot Demarcation', 'Peaceful Neighborhood'],
        }
    ]

    project_objs = {}
    for pdata in projects_data:
        proj, _ = Project.objects.update_or_create(slug=pdata['slug'], defaults=pdata)
        project_objs[pdata['slug']] = proj
    print(f"Loaded {len(project_objs)} Projects.")

    # 3. Properties (Matching screenshot items and specs)
    properties_data = [
        {
            'title': 'Premium Plots at Manipal',
            'slug': 'premium-plots-at-manipal',
            'project': project_objs['green-valley-layout'],
            'property_type': 'residential',
            'location': 'Manipal, Udupi',
            'locality': 'Manipal',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576104',
            'area': Decimal('6.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('4200000.00'),
            'price_per_unit': Decimal('700000.00'),
            'facing': 'East',
            'road_width': '30 ft Road',
            'status': 'available',
            'featured': True,
            'cover_image_url': '/static/images/layout_road.jpg',
            'description': 'Premium residential plot in Manipal with clear title and excellent connectivity, ideal for building your dream home or for high-yield rental investment close to educational institutes and hospitals. Fully converted, demarcated, with asphalted road frontage and immediate registration capability.',
            'features': ['Electricity & Water Ready', '30 ft Wide Road Access', 'Underground Stormwater Drainage', 'Ready to Register', 'Clear Marketable Title', 'Vastu Compliant'],
            'highlights': ['Clear & Marketable Title with 30-year Search', 'Good Road Connectivity to Tiger Circle (2.5 km)', 'Water & Electricity Available at Site', 'High Appreciation Residential Zone', 'Bank Loan Approved from Leading Banks'],
            'approval_status': 'RERA Approved, DTCP Verified',
            'rera_number': 'PRM/KA/RERA/1257/334/PR/241126/006421',
            'clear_title_evidence': 'Verified 30-year Encumbrance Certificate & Registered Sale Deeds',
            'legal_reviewer': 'Adv. K. R. Rao & Associates (High Court of Karnataka)',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Plots in Brahmavar',
            'slug': 'plots-in-brahmavar',
            'project': project_objs['riverside-residency'],
            'property_type': 'residential',
            'location': 'Brahmavar, Udupi',
            'locality': 'Brahmavar',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576213',
            'area': Decimal('5.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('3600000.00'),
            'price_per_unit': Decimal('720000.00'),
            'facing': 'North',
            'road_width': 'Concrete Road',
            'status': 'available',
            'featured': True,
            'cover_image_url': '/static/images/brahmavar_nature.jpg',
            'description': 'Well developed 5 cents residential plot situated within a peaceful gated layout in Brahmavar. Walking distance to schools and public transit, connected by wide concrete roads.',
            'features': ['Concrete Internal Roads', 'Gated Layout with Security Gate', 'Borewell & Piped Water Supply', 'Immediate Khata Transfer', 'Street Lighting'],
            'highlights': ['100% Clear Title', 'Paved Concrete Roads with Drainage', 'Fast Developing Residential Hub', '5 minutes from NH-66'],
            'approval_status': 'DTCP Approved, Ready for Construction',
            'rera_number': 'RERA/KA/2026/004812',
            'clear_title_evidence': 'Legal Scrutiny Report by Senior Counsel',
            'legal_reviewer': 'Adv. M. Shenoy',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'DTCP Approved Plots',
            'slug': 'dtcp-approved-plots-karkala',
            'project': project_objs['gateway-enclave'],
            'property_type': 'residential',
            'location': 'Karkala, Udupi',
            'locality': 'Karkala',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '574104',
            'area': Decimal('4.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('2800000.00'),
            'price_per_unit': Decimal('700000.00'),
            'facing': 'North-East',
            'road_width': '30 ft Road',
            'status': 'available',
            'featured': True,
            'cover_image_url': '/static/images/udupi_barkur_land.jpg',
            'description': 'Affordable 4 cents plot in an approved layout near Karkala town. Level dry land with excellent soil conditions, electricity, and reliable municipal drinking water line.',
            'features': ['Electricity & Water', 'Well Developed Surroundings', 'Approved Layout Plan', 'Immediate Registry'],
            'highlights': ['DTCP Sanctioned Layout', 'Clear Single-Owner Title', 'Ideal for Low-cost independent home', 'Close to Karkala Main Bus Stand'],
            'approval_status': 'DTCP Sanctioned, Clear Marketable Title',
            'rera_number': '',
            'clear_title_evidence': 'Title Verification Certificate Ref #KL-2026-99',
            'legal_reviewer': 'Adv. B. Hegde',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Plots Near Saligrama',
            'slug': 'plots-near-saligrama',
            'project': project_objs['coastal-palms-estate'],
            'property_type': 'residential',
            'location': 'Saligrama, Udupi',
            'locality': 'Saligrama',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576225',
            'area': Decimal('7.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('4800000.00'),
            'price_per_unit': Decimal('685714.00'),
            'facing': 'East',
            'road_width': 'Wide Roads',
            'status': 'available',
            'featured': True,
            'cover_image_url': '/static/images/coconut_plot.jpg',
            'description': 'Expansive 7 cents residential site in Saligrama, peaceful coastal green ambiance with wide road frontage. Ready for instant villa construction or boutique homestay setup.',
            'features': ['7 Cents Area', 'Wide Roads', 'Ready for Construction', 'Clear Boundary Markers', 'Borewell Water'],
            'highlights': ['1 km to National Highway 66', 'Clear Marketable Title', 'Compound Wall Demarcation Done', 'High Capital Growth Belt'],
            'approval_status': 'RERA Approved Layout, Clear Title',
            'rera_number': 'PRM/KA/RERA/1257/334/PR/241126/007190',
            'clear_title_evidence': 'Verification Document Pack #SG-576-2026',
            'legal_reviewer': 'Adv. S. K. Bhat',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Corner Plot in Brahmavar',
            'slug': 'corner-plot-brahmavar',
            'project': project_objs['riverside-residency'],
            'property_type': 'corner_plot',
            'location': 'Brahmavar, Udupi',
            'locality': 'Brahmavar',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576213',
            'area': Decimal('5.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('3600000.00'),
            'price_per_unit': Decimal('720000.00'),
            'facing': 'North-East',
            'road_width': 'Dual 30ft Roads',
            'status': 'available',
            'featured': False,
            'cover_image_url': '/static/images/brahmavar_nature.jpg',
            'description': 'Prime corner plot featuring dual frontage on 30ft asphalt roads. Superior natural ventilation, Vastu compliance, and unmatched building layout flexibility.',
            'features': ['Dual Road Frontage', 'North-East Corner', 'Clear Demarcation', 'Water & Electric Pole'],
            'highlights': ['Premium Corner Location', 'Double Road Advantage', 'Higher Resale Value', 'Gated Layout Security'],
            'approval_status': 'DTCP Approved, Ready to Register',
            'rera_number': '',
            'clear_title_evidence': 'Verified 30-year Search Report',
            'legal_reviewer': 'Adv. M. Shenoy',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Investment Plot in Udupi',
            'slug': 'investment-plot-udupi-city',
            'project': None,
            'property_type': 'investment',
            'location': 'Udupi, Karnataka',
            'locality': 'Udupi',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576101',
            'area': Decimal('5.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('3200000.00'),
            'price_per_unit': Decimal('640000.00'),
            'facing': 'South',
            'road_width': '25 ft Tar Road',
            'status': 'available',
            'featured': False,
            'cover_image_url': '/static/images/palm_estate.jpg',
            'description': 'High appreciation land parcel in the expanding Udupi city corridor. Surrounded by modern residential villas, hospitals, and commercial establishments.',
            'features': ['Prime Location', 'High Appreciation Corridor', 'Piped Water Connection', 'Immediate Possession'],
            'highlights': ['Strong Rental & Resale Demand', 'Within 3 km of Udupi City Center', '100% Freehold Title', 'Zero Legal Encumbrances'],
            'approval_status': 'Converted Land, Legal Title Clear',
            'rera_number': '',
            'clear_title_evidence': 'Tahsildar Conversion Order & EC Verification',
            'legal_reviewer': 'Adv. K. R. Rao & Associates',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Highway Commercial Plot at Ambagilu',
            'slug': 'highway-commercial-plot-ambagilu',
            'project': None,
            'property_type': 'commercial',
            'location': 'Ambagilu, Udupi',
            'locality': 'Ambagilu',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '576105',
            'area': Decimal('10.00'),
            'area_unit': 'cents',
            'price_inr': Decimal('9500000.00'),
            'price_per_unit': Decimal('950000.00'),
            'facing': 'West',
            'road_width': '60 ft Main Road',
            'status': 'available',
            'featured': False,
            'cover_image_url': '/static/images/malpe_coastal.jpg',
            'description': 'Direct main road frontage plot suitable for commercial complex, clinic, showroom, or mixed-use building. High traffic corridor with prominent visibility.',
            'features': ['60 ft Main Road Access', 'Commercial Zoning Approved', '3-Phase Power Available', 'Municipal Drainage'],
            'highlights': ['High Commercial Footfall', 'High Visibility Frontage', 'Rapidly Growing Market Zone', 'Clear Commercial Sanction'],
            'approval_status': 'Commercial Conversion Approved',
            'rera_number': '',
            'clear_title_evidence': 'Full Commercial Scrutiny Report 2026',
            'legal_reviewer': 'Adv. K. R. Rao & Associates',
            'verified_date': timezone.now().date(),
        },
        {
            'title': 'Residential Plot in Kaup',
            'slug': 'residential-plot-kaup',
            'project': None,
            'property_type': 'residential',
            'location': 'Kaup, Udupi',
            'locality': 'Kaup',
            'district': 'Udupi',
            'state': 'Karnataka',
            'pin_code': '574106',
            'area': Decimal('4.50'),
            'area_unit': 'cents',
            'price_inr': Decimal('2400000.00'),
            'price_per_unit': Decimal('533333.00'),
            'facing': 'East',
            'road_width': '25 ft Road',
            'status': 'available',
            'featured': False,
            'cover_image_url': '/static/images/kaup_coastal.jpg',
            'description': 'Scenic residential plot located just 1.5 km from Kaup Lighthouse and beach. Calm, lush green environment with easy access to NH 66 and Kaup market.',
            'features': ['Lush Greenery', 'Near Highway & Beach', 'Piped Drinking Water', 'Level Dry Ground'],
            'highlights': ['Peaceful Coastal Lifestyle', 'Affordable Ticket Size', 'Clear Single-Owner RTC', 'Ready to Build'],
            'approval_status': 'Approved Residential Site, Clear Title',
            'rera_number': '',
            'clear_title_evidence': 'Title Deeds Verified by Local Panel',
            'legal_reviewer': 'Adv. S. K. Bhat',
            'verified_date': timezone.now().date(),
        },
    ]

    for pdata in properties_data:
        prop, created = Property.objects.update_or_create(slug=pdata['slug'], defaults=pdata)
        
        # Add gallery images with real authentic photography
        prop.images.all().delete()
        PropertyImage.objects.create(
            property_obj=prop,
            image_url=prop.cover_image_url,
            alt_text=f"{prop.title} Real Site View",
            sort_order=1,
            is_cover=True
        )
        PropertyImage.objects.create(
            property_obj=prop,
            image_url='/static/images/coconut_plot.jpg',
            alt_text=f"{prop.title} Layout View",
            sort_order=2,
            is_cover=False
        )
        PropertyImage.objects.create(
            property_obj=prop,
            image_url='/static/images/layout_road.jpg',
            alt_text=f"{prop.title} Paved Road Frontage",
            sort_order=3,
            is_cover=False
        )
        PropertyImage.objects.create(
            property_obj=prop,
            image_url='/static/images/udupi_barkur_land.jpg',
            alt_text=f"{prop.title} Surroundings",
            sort_order=4,
            is_cover=False
        )

        # Add verification document
        if not prop.documents.exists():
            PropertyDocument.objects.create(
                property_obj=prop,
                title='30-Year Encumbrance Search & Legal Opinion',
                document_type='Legal Title Opinion',
                verified_by='Panel Legal Counsel',
                is_verified=True
            )

    print(f"Loaded {len(properties_data)} Properties with gallery images & documents.")

    # 4. FAQs (Pin to Pin as in Section 10 of Specification)
    faqs_data = [
        {
            'question': 'Which locations do you serve?',
            'answer': 'We specialize exclusively in residential plots, commercial land parcels, and plotted layouts across Udupi, Manipal, Brahmavar, Karkala, Saligrama, Kaup, Kundapura, and surrounding coastal Karnataka regions.',
            'category': 'general',
            'keywords': 'locations, area, where, serve, udupi, manipal, brahmavar, karkala, saligrama',
            'sort_order': 1,
        },
        {
            'question': 'What plot sizes are available?',
            'answer': 'We offer a wide selection of plot sizes starting from compact 3 cents to 5 cents (ideal for budget independent villas and homes), 6 to 10 cents for spacious luxury homes, and multi-acre parcels for investment and layout development.',
            'category': 'general',
            'keywords': 'size, cents, area, dimension, sqft, acre, minimum',
            'sort_order': 2,
        },
        {
            'question': 'How do I enquire or book a site visit?',
            'answer': 'You can submit an enquiry directly on our website using the "Enquire Now" button on any listing, or fill out the Buyer Enquiry form on our Buy page. You can also call us directly at +91 98765 43210. Our sales team will get in touch promptly to arrange an accompanied site visit.',
            'category': 'buying',
            'keywords': 'enquire, site visit, booking, contact, inspect, schedule, appointment',
            'sort_order': 3,
        },
        {
            'question': 'Can I arrange a site visit? How do I contact 99SquareProperties?',
            'answer': 'Yes, we provide free accompanied site visits with our local property specialists Monday to Sunday. Contact us at +91 98765 43210, email enquiry@99squareproperties.com, or visit our office at Court Road, Udupi.',
            'category': 'visiting',
            'keywords': 'visit, tour, office, phone, address, timings, map',
            'sort_order': 4,
        },
        {
            'question': 'How can I list land for sale?',
            'answer': 'If you own land in Udupi district or coastal Karnataka, head to our "Sell Your Land" page and fill in your property details including locality, area, expected price, and upload title documents if available. Our verification team will review your submission within 24-48 business hours.',
            'category': 'selling',
            'keywords': 'sell, list, owner, submit property, sell land, seller',
            'sort_order': 5,
        },
        {
            'question': 'What documents should a seller provide?',
            'answer': 'Sellers are requested to provide copies of the RTC (Pahani), Title Deed / Registered Sale Deed, Mutation Register (MR) extract, latest 30-year Encumbrance Certificate (EC), Land Conversion Order (if applicable), and property survey sketch.',
            'category': 'selling',
            'keywords': 'documents, paperwork, rtc, deed, title, ec, pahani, conversion',
            'sort_order': 6,
        },
        {
            'question': 'Are the titles and approvals legally verified?',
            'answer': 'Yes. At 99SquareProperties, we take title verification very seriously. Every listing published on our platform undergoes rigorous title scrutiny by our senior legal counsel, checking 30-year encumbrances, RERA registration, DTCP approvals, and conversion records before publication.',
            'category': 'legal',
            'keywords': 'rera, dtcp, legal, verification, clear title, lawyer, genuine',
            'sort_order': 7,
        },
        {
            'question': 'Are prices negotiable?',
            'answer': 'Our published prices reflect transparent, verified seller and developer market rates. For serious buyers who have completed site visits, minor commercial discussions and tailored payment milestones can be facilitated with the owner through our sales team.',
            'category': 'pricing',
            'keywords': 'price, negotiable, discount, payment, installments, rate',
            'sort_order': 8,
        },
    ]

    for fdata in faqs_data:
        FAQ.objects.update_or_create(question=fdata['question'], defaults=fdata)
    print(f"Loaded {len(faqs_data)} FAQs.")

    # 5. Blog Posts (matching Screen 10)
    blog_data = [
        {
            'title': 'Things to Check Before Buying a Residential Plot in Udupi & Manipal',
            'slug': 'things-to-check-before-buying-a-plot',
            'category': 'Buying Guide',
            'author': 'Adv. K. R. Rao & Property Advisory Desk',
            'read_time': '5 min read',
            'published_date_display': 'Mar 10, 2026',
            'cover_image_url': '/static/images/site_survey.jpg',
            'summary': 'A complete step-by-step checklist of legal documents, RERA approvals, zoning clearances, and road connectivity you must verify before paying a booking advance.',
            'content': """
### Essential Checklist for Land Buyers

Buying land or a residential plot is one of the most rewarding real estate investments in India. However, unlike built apartments, purchasing open plots requires diligent scrutiny of land titles, conversion records, and layout approvals.

#### 1. Title Deed and Chain of Documents
Verify 30 years of registered title deeds. Ensure there are no unresolved inheritance disputes or partition ambiguities.

#### 2. Encumbrance Certificate (EC) - Form 15
Always obtain an EC from the Sub-Registrar's Office for at least 30 years to confirm that the property is free from mortgages, court attachments, or bank liens.

#### 3. Land Conversion Certificate (Section 95)
In Karnataka, agricultural land must be converted for non-agricultural (residential or commercial) use under the Karnataka Land Revenue Act. Verify the Deputy Commissioner's conversion order.

#### 4. DTCP / UDA / RERA Layout Approvals
Ensure the layout has valid Town Planning sanctions, approved setbacks, civic amenities reservations, and road widths.
            """
        },
        {
            'title': 'Why Invest in Land in Udupi? Growth Corridors & High Capital Appreciation',
            'slug': 'why-invest-in-land-in-udupi',
            'category': 'Investment Guide',
            'author': '99Square Market Insights',
            'read_time': '4 min read',
            'published_date_display': 'Mar 5, 2026',
            'cover_image_url': '/static/images/udupi_barkur_land.jpg',
            'summary': 'Explore why the Udupi-Manipal education hub and NH-66 coastal highway belt offer stable 12-16% annual land appreciation.',
            'content': """
### The Coastal Karnataka Growth Story

Udupi and Manipal represent a unique blend of world-class educational institutions, healthcare infrastructure, spiritual tourism, and robust highway connectivity.

#### Prime Factors Driving Appreciation:
- **Manipal University Town**: Constant influx of faculty, students, and healthcare professionals creates strong rental and land demand.
- **National Highway 66 Expansion**: Seamless 4-lane connectivity between Mangaluru, Udupi, Kundapura, and Goa.
- **Limited Supply of Clear Title Land**: Plotted developments with verified RERA/DTCP approvals command strong premium resale value.
            """
        },
        {
            'title': 'Residential vs Commercial Plots: What to Choose for Maximum ROI?',
            'slug': 'residential-vs-commercial-plots',
            'category': 'Market Trends',
            'author': 'Real Estate Investment Team',
            'read_time': '6 min read',
            'published_date_display': 'Feb 26, 2026',
            'cover_image_url': '/static/images/property_deed.jpg',
            'summary': 'Understand the capital requirement, rental yield potential, zoning restrictions, and resale dynamics between residential and commercial plots.',
            'content': """
### Comparing Land Assets for Your Portfolio

When deciding where to allocate capital, both residential and commercial plots have distinctive advantages depending on your investment horizon and budget.

- **Residential Plots**: Lower ticket size, high liquidity, easier mortgage financing from banks, and immediate end-user demand.
- **Commercial Plots**: Higher rental yields upon construction, longer lease periods with corporate tenants, and higher capital value along major arterial roads.
            """
        }
    ]

    for bdata in blog_data:
        BlogPost.objects.update_or_create(slug=bdata['slug'], defaults=bdata)
    print(f"Loaded {len(blog_data)} Blog Posts.")

    # 6. Sample Enquiries & Pipeline Records (Matching Screen 11 Admin dashboard)
    buyer1, _ = Buyer.objects.get_or_create(
        email='rahul.k@example.com',
        defaults={
            'full_name': 'Rahul K. (Buyer)',
            'phone': '+91 98451 23456',
            'preferred_location': 'Manipal',
            'budget_range': '₹ 40 - 60 Lakhs',
            'plot_size': '6 Cents',
            'purpose': 'home_construction'
        }
    )

    seller1, _ = Seller.objects.get_or_create(
        email='sneha.patel@example.com',
        defaults={
            'full_name': 'Sneha P. (Seller)',
            'phone': '+91 97412 34567',
            'property_location': 'Brahmavar Main Road, Udupi',
            'land_type': 'residential_plot',
            'area': Decimal('10.00'),
            'area_unit': 'cents',
            'expected_price': Decimal('7000000.00'),
            'ownership_declaration': True
        }
    )

    prop_manipal = Property.objects.filter(slug='premium-plots-at-manipal').first()
    
    enq1, _ = Enquiry.objects.get_or_create(
        email='rahul.k@example.com',
        enquiry_type='buyer',
        defaults={
            'name': 'Rahul K. (Buyer)',
            'phone': '+91 98451 23456',
            'location': 'Manipal',
            'budget': '₹ 40 - 60 Lakhs',
            'plot_size': '6 Cents',
            'property': prop_manipal,
            'buyer': buyer1,
            'status': 'new',
            'source': 'property_detail_page',
            'message': 'Interested in inspecting the 6 cents plot in Manipal. Please schedule a site visit this Saturday.',
            'consent_marketing': True
        }
    )

    enq2, _ = Enquiry.objects.get_or_create(
        email='sneha.patel@example.com',
        enquiry_type='seller',
        defaults={
            'name': 'Sneha P. (Seller)',
            'phone': '+91 97412 34567',
            'location': 'Brahmavar Main Road',
            'budget': '₹ 70 Lakhs',
            'plot_size': '10 Cents',
            'seller': seller1,
            'status': 'contacted',
            'source': 'seller_page',
            'message': 'Looking to sell 10 cents prime residential plot on Brahmavar main road. 30-year clean EC available.',
            'consent_marketing': False
        }
    )

    enq3, _ = Enquiry.objects.get_or_create(
        email='amith.m@example.com',
        enquiry_type='buyer',
        defaults={
            'name': 'Amith M. (Buyer)',
            'phone': '+91 94481 98765',
            'location': 'Saligrama',
            'budget': '₹ 40 - 60 Lakhs',
            'plot_size': '7 Cents',
            'status': 'site_visit',
            'source': 'buyer_page',
            'message': 'Looking for an investment plot near Saligrama. Need confirmation on RERA registration details.',
            'consent_marketing': True
        }
    )

    # 7. Sample Verified Email Subscribers
    sub1, _ = EmailSubscriber.objects.get_or_create(
        email='investor.udupi@example.com',
        defaults={
            'status': 'active',
            'verified_at': timezone.now(),
            'consent_source': 'buyer_form_checkbox'
        }
    )
    sub2, _ = EmailSubscriber.objects.get_or_create(
        email='manipal.plots@example.com',
        defaults={
            'status': 'active',
            'verified_at': timezone.now(),
            'consent_source': 'footer_newsletter'
        }
    )
    sub3, _ = EmailSubscriber.objects.get_or_create(
        email='pending.user@example.com',
        defaults={
            'status': 'pending',
            'consent_source': 'buyer_enquiry'
        }
    )
    print("Loaded sample Enquiries and Subscribers.")

    # 8. Sample Campaign & Audit Log
    AuditLog.objects.create(
        admin_user=admin_user,
        action='System Initialized',
        entity_type='System',
        entity_id='0',
        details='Initial database seed with verified properties, FAQs, and sample enquiries completed successfully.'
    )

    print("99SquareProperties seeding completed successfully!")

if __name__ == '__main__':
    run_seed()
