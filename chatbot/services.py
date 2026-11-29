import re
from django.db.models import Q
from chatbot.models import FAQ, ChatbotInteraction
from properties.models import Project, Property

class ChatbotService:
    """
    Intelligent FAQ and project retrieval chatbot engine for 99 Square Properties.
    - Answers only verified information.
    - Provides direct links to projects, buyer enquiry, seller enquiry, and contact.
    - Gracefully hands off to human advisory if uncertain.
    """

    @classmethod
    def process_message(cls, message, session_id='guest'):
        cleaned_msg = message.strip()
        lower_msg = cleaned_msg.lower()

        if not cleaned_msg:
            return {
                'ok': True,
                'reply': "Please ask a question or select one of the quick options below.",
                'links': [],
                'is_fallback': False
            }

        # 1. Quick Action & Greeting Triggers
        if lower_msg in ['hi', 'hello', 'hey', 'start', 'good morning', 'good evening']:
            return {
                'ok': True,
                'reply': "Hello. Welcome to 99 Square Properties. Are you looking to acquire a verified residential layout plot, list your land for sale, or explore our ongoing projects in Ramohalli and Kengeri, Bengaluru?",
                'quick_options': ["Ongoing Projects", "Buyer Enquiry", "Sell Land", "Office Location", "Contact Advisor"],
                'links': [],
                'is_fallback': False
            }

        # 2. Location matches (Search matching properties / projects)
        locations = ['ramohalli', 'kengeri', 'byrohalli', 'bheemanakuppe', 'bengaluru', 'bangalore', 'mysore road', 'kempegowda', 'kumbalgodu', 'manipal', 'udupi', 'brahmavar', 'saligrama', 'karkala']
        for loc in locations:
            if loc in lower_msg and 'which locations' not in lower_msg:
                matching_props = Property.objects.filter(status='available').filter(
                    Q(location__icontains=loc) | Q(locality__icontains=loc) | Q(title__icontains=loc)
                )[:3]
                if matching_props.exists():
                    p_links = [{'label': f"{p.title} - {p.formatted_price}", 'url': p.get_absolute_url()} for p in matching_props]
                    return {
                        'ok': True,
                        'reply': f"Here are verified plots currently available in {loc.title()}:",
                        'links': p_links + [{'label': f"View all plots in {loc.title()}", 'url': f"/projects/"}],
                        'is_fallback': False
                    }
                
                matching_projects = Project.objects.filter(
                    Q(location__icontains=loc) | Q(name__icontains=loc) | Q(description__icontains=loc)
                )[:3]
                if matching_projects.exists():
                    p_links = [{'label': f"{p.name} - {p.location}", 'url': p.get_absolute_url()} for p in matching_projects]
                    return {
                        'ok': True,
                        'reply': f"Here are verified projects currently available in the {loc.title()} area:",
                        'links': p_links + [{'label': 'View All Projects', 'url': '/projects/'}],
                        'is_fallback': False
                    }

        # 3. Match against Approved FAQs
        words = re.findall(r'\b[a-z]{3,}\b', lower_msg)
        faqs = FAQ.objects.filter(is_published=True)
        best_faq = None
        best_score = 0

        for faq in faqs:
            score = 0
            q_lower = faq.question.lower()
            a_lower = faq.answer.lower()
            kw_lower = (faq.keywords or '').lower()

            if lower_msg in q_lower or q_lower in lower_msg:
                score += 15

            for w in words:
                if w in q_lower:
                    score += 4
                if w in kw_lower:
                    score += 6
                if w in a_lower:
                    score += 1

            if score > best_score:
                best_score = score
                best_faq = faq

        if best_faq and best_score >= 4:
            ChatbotInteraction.objects.create(
                session_id=session_id,
                user_query=message,
                bot_reply=best_faq.answer,
                matched_faq=best_faq,
                is_fallback=False
            )
            return {
                'ok': True,
                'reply': best_faq.answer,
                'matched_category': best_faq.category,
                'links': [
                    {'label': 'Explore Layout Projects', 'url': '/projects/'},
                    {'label': 'Speak with an Advisor', 'url': '/contact/'}
                ],
                'is_fallback': False
            }

        # 4. Action Keywords
        if 'browse' in lower_msg or 'project' in lower_msg or 'layout' in lower_msg:
            projects = Project.objects.all()[:4]
            proj_links = [{'title': p.name, 'url': p.get_absolute_url(), 'location': p.location} for p in projects]
            return {
                'ok': True,
                'reply': f"We have {Project.objects.count()} active residential layout projects currently listed across Ramohalli, Byrohalli, and Kengeri, West Bengaluru.",
                'links': [{'label': 'View All Layout Projects', 'url': '/projects/'}] + [{'label': f"{p['title']} ({p['location']})", 'url': p['url']} for p in proj_links],
                'is_fallback': False
            }

        if 'buy' in lower_msg or 'buyer' in lower_msg or 'looking to buy' in lower_msg or 'plot' in lower_msg:
            return {
                'ok': True,
                'reply': "You can explore our ongoing layout projects or register your specific plot requirements on our Buyer Enquiry page.",
                'links': [
                    {'label': 'Open Buyer Enquiry Form', 'url': '/buyer-enquiry/'},
                    {'label': 'Explore Layout Projects', 'url': '/projects/'}
                ],
                'is_fallback': False
            }

        if 'sell' in lower_msg or 'list my land' in lower_msg or 'sell land' in lower_msg:
            return {
                'ok': True,
                'reply': "To sell your land or plot, please submit your property location, land area, and expected price on our Seller Enquiry page. Every listing is reviewed by our team before onboarding.",
                'links': [
                    {'label': 'Submit Land on Seller Page', 'url': '/seller-enquiry/'}
                ],
                'is_fallback': False
            }

        if 'contact' in lower_msg or 'phone' in lower_msg or 'call' in lower_msg or 'office address' in lower_msg or 'office location' in lower_msg:
            return {
                'ok': True,
                'reply': "You can reach 99 Square Properties directly at 08884980222 or visit our office Near Nayara Petrol Bunk, Byrohalli Road, Ramohalli, Kengeri Hobli, Bengaluru, Karnataka - 560074.",
                'links': [
                    {'label': 'Contact Us & View Map', 'url': '/contact/'},
                    {'label': 'Call 08884980222', 'url': 'tel:08884980222'},
                    {'label': 'Open Google Maps Directions', 'url': 'https://maps.app.goo.gl/hGau31pXvjp1NKp7A'}
                ],
                'is_fallback': False
            }

        # 5. Safe Fallback / Handoff to human advisor
        fallback_reply = (
            "Thank you for your enquiry. Specific project availability, legal title parameters, and pricing details are verified directly by our senior team. "
            "Please call us at 08884980222 or submit an enquiry form so our advisors can assist you immediately."
        )

        ChatbotInteraction.objects.create(
            session_id=session_id,
            user_query=message,
            bot_reply=fallback_reply,
            is_fallback=True
        )

        return {
            'ok': True,
            'reply': fallback_reply,
            'links': [
                {'label': 'Submit Buyer Enquiry', 'url': '/buyer-enquiry/'},
                {'label': 'Contact Us Directly', 'url': '/contact/'},
                {'label': 'Explore Ongoing Projects', 'url': '/projects/'}
            ],
            'is_fallback': True
        }
