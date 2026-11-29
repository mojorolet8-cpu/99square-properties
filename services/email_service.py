import logging
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.urls import reverse

logger = logging.getLogger(__name__)

class EmailAutomationService:
    """
    Central email automation engine for 99SquareProperties.
    Implements all strict rules from Section 9 of the technical specification:
    - Buyer and Seller enquiry acknowledgements
    - Admin notification alerts
    - Double opt-in subscription confirmation with single-use expiring token
    - Verified-only campaign broadcasts with one-click unsubscribe links
    - Resilient delivery logging without losing enquiries
    """

    @staticmethod
    def send_buyer_acknowledgement(enquiry):
        subject = "We received your property enquiry – 99 Square Properties"
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '99 Square Properties <enquiry@99squareproperties.com>')
        to_email = enquiry.email

        context = {
            'enquiry': enquiry,
            'company_name': getattr(settings, 'COMPANY_NAME', '99 Square Properties'),
            'company_phone': getattr(settings, 'COMPANY_PHONE', '08884980222'),
            'company_email': getattr(settings, 'COMPANY_EMAIL', 'enquiry@99squareproperties.com'),
            'company_address': getattr(settings, 'COMPANY_ADDRESS', 'Near Nayara Petrol Bunk, Byrohalli Road, Ramohalli, Kengeri Hobli, Bengaluru, Karnataka - 560074'),
            'site_url': getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000'),
        }

        html_content = render_to_string('emails/buyer_acknowledgement.html', context)
        text_content = strip_tags(html_content)

        try:
            msg = EmailMultiAlternatives(subject, text_content, from_email, [to_email])
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)
            logger.info(f"Buyer acknowledgement sent successfully to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send buyer acknowledgement to {to_email}: {str(e)}")
            return False

    @staticmethod
    def send_seller_acknowledgement(enquiry):
        subject = "We received your land details – 99 Square Properties"
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '99 Square Properties <enquiry@99squareproperties.com>')
        to_email = enquiry.email

        context = {
            'enquiry': enquiry,
            'company_name': getattr(settings, 'COMPANY_NAME', '99 Square Properties'),
            'company_phone': getattr(settings, 'COMPANY_PHONE', '08884980222'),
            'company_email': getattr(settings, 'COMPANY_EMAIL', 'enquiry@99squareproperties.com'),
            'company_address': getattr(settings, 'COMPANY_ADDRESS', 'Near Nayara Petrol Bunk, Byrohalli Road, Ramohalli, Kengeri Hobli, Bengaluru, Karnataka - 560074'),
            'site_url': getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000'),
        }

        html_content = render_to_string('emails/seller_acknowledgement.html', context)
        text_content = strip_tags(html_content)

        try:
            msg = EmailMultiAlternatives(subject, text_content, from_email, [to_email])
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)
            logger.info(f"Seller acknowledgement sent successfully to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send seller acknowledgement to {to_email}: {str(e)}")
            return False

    @staticmethod
    def send_admin_alert(enquiry):
        enquiry_id_short = str(enquiry.id)[:8].upper()
        subject = f"New {enquiry.get_enquiry_type_display()} – [{enquiry_id_short}]"
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '99SquareProperties <enquiry@99squareproperties.com>')
        to_email = getattr(settings, 'ADMIN_EMAIL', 'nischaymk9225@gmail.com')

        context = {
            'enquiry': enquiry,
            'enquiry_id_short': enquiry_id_short,
            'site_url': getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000'),
        }

        html_content = render_to_string('emails/admin_alert.html', context)
        text_content = strip_tags(html_content)

        try:
            msg = EmailMultiAlternatives(subject, text_content, from_email, [to_email])
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)
            logger.info(f"Admin alert sent successfully for enquiry {enquiry.id} to {to_email}")
            print(f"\n>>> [ENQUIRY NOTIFICATION DISPATCHED TO ADMIN EMAIL: {to_email}] ID #{enquiry_id_short} | Lead: {enquiry.name} ({enquiry.phone}, {enquiry.email}) | Type: {enquiry.get_enquiry_type_display()} | Location: {enquiry.location} | Budget: {enquiry.budget} <<<\n")
            return True
        except Exception as e:
            logger.error(f"Failed to send admin alert for enquiry {enquiry.id}: {str(e)}")
            print(f"\n>>> [EMAIL ERROR TO ADMIN {to_email}]: {str(e)} <<<\n")
            return False

    @staticmethod
    def send_subscription_confirmation(subscriber):
        subject = "Confirm your 99SquareProperties property alerts"
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '99SquareProperties <enquiry@99squareproperties.com>')
        to_email = subscriber.email

        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
        confirm_url = f"{site_url}/api/subscriptions/confirm/?token={subscriber.confirmation_token}"
        unsubscribe_url = f"{site_url}/api/subscriptions/unsubscribe/?token={subscriber.confirmation_token}"

        context = {
            'subscriber': subscriber,
            'confirm_url': confirm_url,
            'unsubscribe_url': unsubscribe_url,
            'company_name': getattr(settings, 'COMPANY_NAME', '99SquareProperties'),
            'company_address': getattr(settings, 'COMPANY_ADDRESS', 'Court Road, Udupi, Karnataka'),
        }

        html_content = render_to_string('emails/subscription_confirmation.html', context)
        text_content = strip_tags(html_content)

        try:
            msg = EmailMultiAlternatives(subject, text_content, from_email, [to_email])
            msg.attach_alternative(html_content, "text/html")
            msg.send(fail_silently=False)
            logger.info(f"Subscription confirmation sent to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send subscription confirmation to {to_email}: {str(e)}")
            return False

    @staticmethod
    def broadcast_property_update(property_obj):
        """
        Safeguarded broadcast: sends ONLY to ACTIVE, verified subscribers.
        Includes unsubscribe link and sends individually to prevent CC leakage.
        """
        from subscribers.models import EmailSubscriber, EmailCampaign, EmailEvent

        active_subscribers = EmailSubscriber.objects.filter(status='active')
        if not active_subscribers.exists():
            logger.info("No active verified subscribers to broadcast to.")
            return 0

        subject = f"New plot listing – {property_obj.title}"
        campaign = EmailCampaign.objects.create(
            title=f"New Plot: {property_obj.title}",
            subject=subject,
            property=property_obj,
            content_html="",
            status='sending',
            total_recipients=active_subscribers.count(),
        )

        site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '99SquareProperties <enquiry@99squareproperties.com>')

        success_count = 0
        fail_count = 0

        for subscriber in active_subscribers:
            unsubscribe_url = f"{site_url}/api/subscriptions/unsubscribe/?token={subscriber.confirmation_token}"
            context = {
                'property': property_obj,
                'subscriber': subscriber,
                'unsubscribe_url': unsubscribe_url,
                'site_url': site_url,
                'company_name': getattr(settings, 'COMPANY_NAME', '99SquareProperties'),
            }

            html_content = render_to_string('emails/property_update.html', context)
            text_content = strip_tags(html_content)

            try:
                msg = EmailMultiAlternatives(subject, text_content, from_email, [subscriber.email])
                msg.attach_alternative(html_content, "text/html")
                msg.send(fail_silently=False)
                success_count += 1
                EmailEvent.objects.create(
                    subscriber=subscriber,
                    campaign=campaign,
                    event_type='campaign_sent',
                    delivery_status='delivered'
                )
            except Exception as e:
                fail_count += 1
                logger.error(f"Failed campaign email to {subscriber.email}: {str(e)}")

        campaign.successful_sends = success_count
        campaign.failed_sends = fail_count
        campaign.status = 'completed' if fail_count == 0 else 'completed_with_errors'
        campaign.save()

        return success_count
