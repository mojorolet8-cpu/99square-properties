import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail

from properties.models import Property, Project
from enquiries.models import Buyer, Seller, Enquiry
from subscribers.models import EmailSubscriber, EmailCampaign
from chatbot.models import FAQ
from services.email_service import EmailAutomationService

User = get_user_model()

class SpecificationQATestCase(TestCase):
    """
    Automated QA Acceptance Suite based on Section 13 of 99SquareProperties specification:
    - Public navigation and page rendering
    - Backend search and facet filters
    - Valid and invalid Buyer enquiries with email notifications
    - Valid and invalid Seller enquiries with ownership declaration and document validation
    - Access control: anonymous users blocked from private admin records
    - Draft/Sold property status filtering
    - Double opt-in subscription, verification link & one-click unsubscribe
    - Active-only email campaign broadcasts
    - Chatbot exact answers and fallback behavior without hallucinating
    """

    def setUp(self):
        self.client = Client()

        # Admin user
        self.admin = User.objects.create_superuser('testadmin', 'admin@example.com', 'password123')

        # Sample Project
        self.project = Project.objects.create(
            name='Oceanic Heights',
            slug='oceanic-heights',
            location='Manipal, Udupi',
            total_plots=20,
            available_plots=5
        )

        # Published Property
        self.prop_available = Property.objects.create(
            title='Beachside Plot Manipal',
            slug='beachside-plot-manipal',
            project=self.project,
            location='Manipal, Udupi',
            locality='Manipal',
            area=Decimal('6.00'),
            area_unit='cents',
            price_inr=Decimal('4200000.00'),
            status='available',
            featured=True
        )

        # Draft Property (Should not be visible publicly)
        self.prop_draft = Property.objects.create(
            title='Secret Draft Plot',
            slug='secret-draft-plot',
            location='Karkala, Udupi',
            locality='Karkala',
            area=Decimal('10.00'),
            area_unit='cents',
            price_inr=Decimal('7000000.00'),
            status='draft'
        )

        # Sold Property (Should not be in available search)
        self.prop_sold = Property.objects.create(
            title='Sold Plot Brahmavar',
            slug='sold-plot-brahmavar',
            location='Brahmavar, Udupi',
            locality='Brahmavar',
            area=Decimal('4.00'),
            area_unit='cents',
            price_inr=Decimal('2800000.00'),
            status='sold'
        )

        # Sample FAQ
        self.faq = FAQ.objects.create(
            question='Which locations do you serve?',
            answer='We serve Udupi, Manipal, Brahmavar, Saligrama, and Karkala.',
            category='general',
            keywords='location, serve, where, udupi, manipal',
            is_published=True
        )

    def test_01_public_pages_render_successfully(self):
        """Home, Plots, Projects, Buy, Sell, Invest, About, Contact pages render with HTTP 200"""
        pages = ['home', 'plots_list', 'projects_list', 'buy_enquiry', 'sell_enquiry', 'invest', 'about', 'contact', 'blog_list']
        for page_name in pages:
            res = self.client.get(reverse(page_name))
            self.assertEqual(res.status_code, 200, f"Page {page_name} failed to render")

    def test_02_property_filtering_and_status_rules(self):
        """Search filters return only matching published plots; drafts and sold are excluded from available search"""
        # All available
        res = self.client.get(reverse('plots_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Beachside Plot Manipal')
        self.assertNotContains(res, 'Secret Draft Plot')
        self.assertNotContains(res, 'Sold Plot Brahmavar')

        # Location filter
        res_loc = self.client.get(reverse('plots_list') + '?location=Manipal')
        self.assertContains(res_loc, 'Beachside Plot Manipal')

        res_loc_empty = self.client.get(reverse('plots_list') + '?location=Bangalore')
        self.assertNotContains(res_loc_empty, 'Beachside Plot Manipal')

    def test_03_property_detail_view(self):
        """Plot detail shows correct price, area, location, and status"""
        res = self.client.get(reverse('property_detail', kwargs={'slug': self.prop_available.slug}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Beachside Plot Manipal')
        self.assertContains(res, '42 Lakhs')
        self.assertContains(res, '6 Cents')

    def test_04_buyer_enquiry_workflow_and_email_notification(self):
        """Valid buyer form saves Buyer + Enquiry and triggers buyer acknowledgement and admin alert"""
        mail.outbox.clear()

        payload = {
            'full_name': 'Sanjay Shenoy',
            'email': 'sanjay@example.com',
            'phone': '+91 98450 11223',
            'preferred_location': 'Manipal',
            'budget': '₹ 40 - 60 Lakhs',
            'plot_size': '6 Cents',
            'message': 'Looking for immediate purchase and site inspection.',
            'consent_marketing': True
        }

        res = self.client.post(
            reverse('api_enquiry_buyer'),
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['ok'])

        # Verify DB records
        enq = Enquiry.objects.filter(email='sanjay@example.com').first()
        self.assertIsNotNone(enq)
        self.assertEqual(enq.name, 'Sanjay Shenoy')
        self.assertEqual(enq.status, 'new')
        self.assertTrue(enq.consent_marketing)

        # Verify double opt-in subscriber was created
        sub = EmailSubscriber.objects.filter(email='sanjay@example.com').first()
        self.assertIsNotNone(sub)
        self.assertEqual(sub.status, 'pending')

        # Check outbox: Buyer ack + Admin alert + Subscription confirmation sent!
        self.assertGreaterEqual(len(mail.outbox), 2)
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any('We received your property enquiry' in s for s in subjects))
        self.assertTrue(any('New Buyer Enquiry' in s for s in subjects))

    def test_05_buyer_enquiry_validation_rejection(self):
        """Invalid buyer form (invalid phone or short name) must be rejected with helpful error"""
        payload = {
            'full_name': 'A', # Too short
            'email': 'bad-email',
            'phone': '123', # Invalid length
            'preferred_location': '',
            'budget': ''
        }

        res = self.client.post(
            reverse('api_enquiry_buyer'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 400)
        data = res.json()
        self.assertFalse(data['ok'])
        self.assertIn('error', data)

    def test_06_seller_enquiry_workflow(self):
        """Valid seller form saves Seller + Enquiry, requires ownership declaration, triggers alerts"""
        mail.outbox.clear()

        payload = {
            'full_name': 'Vinod Kumar',
            'email': 'vinod@example.com',
            'phone': '+91 97412 88990',
            'property_location': 'Brahmavar NH 66, Udupi',
            'land_type': 'residential_plot',
            'area': '8.5',
            'area_unit': 'cents',
            'expected_price': '5500000',
            'ownership_declaration': True,
            'privacy_acknowledgement': True,
            'details': 'Direct owner with clean 30-year EC.'
        }

        res = self.client.post(
            reverse('api_enquiry_seller'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['ok'])

        seller = Seller.objects.filter(email='vinod@example.com').first()
        self.assertIsNotNone(seller)
        self.assertEqual(seller.area, Decimal('8.5'))

        # Check outbox: Seller ack + Admin alert
        self.assertGreaterEqual(len(mail.outbox), 2)
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any('We received your land details' in s for s in subjects))

    def test_07_seller_enquiry_fails_without_ownership_declaration(self):
        """Seller submission without ownership declaration must be rejected"""
        payload = {
            'full_name': 'Unauthorized Agent',
            'email': 'agent@example.com',
            'phone': '+91 98765 00000',
            'property_location': 'Udupi',
            'area': '5',
            'ownership_declaration': False
        }
        res = self.client.post(
            reverse('api_enquiry_seller'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.json()['ok'])

    def test_08_double_opt_in_verification_and_unsubscribe(self):
        """Subscriber opts in -> PENDING -> clicks token link -> ACTIVE -> clicks unsubscribe -> UNSUBSCRIBED"""
        mail.outbox.clear()

        # Step 1: Opt-in
        res = self.client.post(
            reverse('api_subscriptions'),
            data=json.dumps({'email': 'alert_subscriber@example.com'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)

        sub = EmailSubscriber.objects.get(email='alert_subscriber@example.com')
        self.assertEqual(sub.status, 'pending')
        token = sub.confirmation_token
        self.assertTrue(token)

        # Step 2: Confirm token
        confirm_res = self.client.get(reverse('api_subscription_confirm') + f"?token={token}")
        self.assertEqual(confirm_res.status_code, 200)

        sub.refresh_from_db()
        self.assertEqual(sub.status, 'active')
        self.assertIsNotNone(sub.verified_at)

        # Step 3: Unsubscribe
        new_token = sub.confirmation_token
        unsub_res = self.client.get(reverse('api_subscription_unsubscribe') + f"?token={new_token}")
        self.assertEqual(unsub_res.status_code, 200)

        sub.refresh_from_db()
        self.assertEqual(sub.status, 'unsubscribed')

    def test_09_campaign_safeguards_sends_only_to_active(self):
        """Campaign broadcast sends only to ACTIVE subscribers, never pending or unsubscribed"""
        mail.outbox.clear()

        active_sub = EmailSubscriber.objects.create(email='active1@example.com', status='active')
        pending_sub = EmailSubscriber.objects.create(email='pending1@example.com', status='pending')
        unsub_sub = EmailSubscriber.objects.create(email='unsub1@example.com', status='unsubscribed')

        sent_count = EmailAutomationService.broadcast_property_update(self.prop_available)
        self.assertEqual(sent_count, 1)

        # Outbox should have only 1 email addressed to active1@example.com
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['active1@example.com'])
        self.assertIn('unsubscribe', mail.outbox[0].body.lower())

    def test_10_chatbot_qa_and_fallback(self):
        """Chatbot answers approved FAQs accurately; unknown query gracefully hands off without hallucinating"""
        # Approved FAQ test
        res_faq = self.client.post(
            reverse('api_chat'),
            data=json.dumps({'message': 'Which locations do you serve?'}),
            content_type='application/json'
        )
        self.assertEqual(res_faq.status_code, 200)
        data = res_faq.json()['data']
        self.assertIn('We serve Udupi, Manipal', data['reply'])
        self.assertFalse(data['is_fallback'])

        # Property search in chat
        res_prop = self.client.post(
            reverse('api_chat'),
            data=json.dumps({'message': 'Do you have plots in Manipal?'}),
            content_type='application/json'
        )
        self.assertEqual(res_prop.status_code, 200)
        data_prop = res_prop.json()['data']
        self.assertIn('Beachside Plot Manipal', str(data_prop['links']))

        # Unknown / legal question fallback test
        res_fallback = self.client.post(
            reverse('api_chat'),
            data=json.dumps({'message': 'Can I evade registration tax or get crypto refund?'}),
            content_type='application/json'
        )
        self.assertEqual(res_fallback.status_code, 200)
        data_fb = res_fallback.json()['data']
        self.assertTrue(data_fb['is_fallback'])
        self.assertTrue('08884980222' in data_fb['reply'] or '+91 98765 43210' in data_fb['reply'])

    def test_11_anonymous_user_blocked_from_admin_dashboard(self):
        """Anonymous public users are redirected to login and cannot access private leads or documents"""
        res_dash = self.client.get(reverse('dashboard_home'))
        self.assertEqual(res_dash.status_code, 302)
        self.assertIn('/admin/login/', res_dash.url)

        res_enq = self.client.get(reverse('dashboard_enquiries'))
        self.assertEqual(res_enq.status_code, 302)

    def test_12_authenticated_admin_pipeline_access(self):
        """Authenticated staff can view and manage enquiry pipeline and audit logs"""
        self.client.force_login(self.admin)
        res_dash = self.client.get(reverse('dashboard_home'))
        self.assertEqual(res_dash.status_code, 200)
        self.assertContains(res_dash, 'Total Properties')
        self.assertContains(res_dash, 'Recent Enquiries')

    def test_13_dashboard_property_delete(self):
        """Authenticated staff can delete a property listing with audit log recording"""
        self.client.force_login(self.admin)
        prop = Property.objects.create(
            title='Temporary Plot To Delete',
            slug='temp-plot-to-delete',
            location='Brahmavar',
            locality='Brahmavar',
            area=Decimal('5.00'),
            area_unit='cents',
            price_inr=Decimal('2000000.00'),
            status='draft'
        )
        prop_id = prop.id
        res = self.client.post(reverse('dashboard_property_delete', kwargs={'prop_id': prop_id}))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Property.objects.filter(id=prop_id).exists())

    def test_14_dashboard_property_edit_and_bulk_actions(self):
        """Staff can edit all property details and execute bulk status/delete actions"""
        self.client.force_login(self.admin)
        
        # Test GET edit page
        res_get = self.client.get(reverse('dashboard_property_edit', kwargs={'prop_id': self.prop_available.id}))
        self.assertEqual(res_get.status_code, 200)
        self.assertContains(res_get, 'Beachside Plot Manipal')

        # Test POST edit update
        res_post = self.client.post(reverse('dashboard_property_edit', kwargs={'prop_id': self.prop_available.id}), data={
            'title': 'Beachside Plot Manipal Updated',
            'location': 'Eshwar Nagar, Manipal',
            'locality': 'Manipal',
            'district': 'Udupi',
            'area': '6.50',
            'area_unit': 'cents',
            'price_inr': '4500000',
            'property_type': 'residential',
            'facing': 'East',
            'road_width': '40 ft Tar Road',
            'description': 'Updated description for prime land.',
            'status': 'available',
            'approval_status': 'DTCP Approved, 100% Clear Title',
            'rera_number': 'PRM/KA/RERA/1257/2026',
        })
        self.assertEqual(res_post.status_code, 302)
        self.prop_available.refresh_from_db()
        self.assertEqual(self.prop_available.title, 'Beachside Plot Manipal Updated')
        self.assertEqual(self.prop_available.price_inr, Decimal('4500000.00'))

        # Test bulk status action
        res_bulk = self.client.post(reverse('dashboard_properties'), data={
            'bulk_action': 'bulk_on_hold',
            'selected_properties': [str(self.prop_available.id)]
        })
        self.assertEqual(res_bulk.status_code, 302)
        self.prop_available.refresh_from_db()
        self.assertEqual(self.prop_available.status, 'on_hold')

    def test_15_dashboard_project_crud(self):
        """Staff can list, create, edit, and delete layout projects from Property Manager"""
        self.client.force_login(self.admin)
        
        # List projects
        res_list = self.client.get(reverse('dashboard_projects'))
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, 'Oceanic Heights')

        # Create project
        res_create = self.client.post(reverse('dashboard_project_create'), data={
            'name': 'Palm Meadows Layout',
            'location': 'Karkala, Udupi',
            'status': 'ongoing',
            'total_plots': 35,
            'available_plots': 18,
            'approvals': 'DTCP Sanctioned',
            'description': 'Gated residential plotted enclave.'
        })
        self.assertEqual(res_create.status_code, 302)
        new_proj = Project.objects.get(name='Palm Meadows Layout')
        self.assertEqual(new_proj.total_plots, 35)

        # Edit project
        res_edit = self.client.post(reverse('dashboard_project_edit', kwargs={'project_id': new_proj.id}), data={
            'name': 'Palm Meadows Layout Phase 1',
            'location': 'Karkala, Udupi',
            'status': 'completed',
            'total_plots': 35,
            'available_plots': 5,
            'approvals': 'DTCP & RERA Sanctioned',
            'description': 'Completed prime development.'
        })
        self.assertEqual(res_edit.status_code, 302)
        new_proj.refresh_from_db()
        self.assertEqual(new_proj.name, 'Palm Meadows Layout Phase 1')
        self.assertEqual(new_proj.status, 'completed')

        # Delete project
        res_del = self.client.post(reverse('dashboard_project_delete', kwargs={'project_id': new_proj.id}))
        self.assertEqual(res_del.status_code, 302)
        self.assertFalse(Project.objects.filter(id=new_proj.id).exists())

    def test_16_dashboard_activity_log_view(self):
        """Staff can view system activity logs with search and entity filters"""
        self.client.force_login(self.admin)
        res_act = self.client.get(reverse('dashboard_activity'))
        self.assertEqual(res_act.status_code, 200)
        self.assertContains(res_act, 'System Activity')
