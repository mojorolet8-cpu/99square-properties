import re
from django.db.models import Q
from chatbot.models import FAQ, ChatbotInteraction
from properties.models import Property

class ChatbotService:
    """
    Intelligent FAQ and property retrieval chatbot engine.
    Pins to specification rules:
    - Never hallucinates unapproved legal/financial claims.
    - Answers only from approved FAQs and published property records.
    - Provides direct clickable links to properties, buyer enquiry, seller enquiry, and contact.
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
                'reply': "Hello! Welcome to 99SquareProperties. Are you looking to buy a verified plot, list your land for sale, or explore our ongoing projects?",
                'quick_options': ["Browse Plots", "Buy a Plot", "Sell My Property", "Project Details", "Contact Advisor"],
                'links': [],
                'is_fallback': False
            }

        if 'browse' in lower_msg or 'view plots' in lower_msg or 'available plots' in lower_msg:
            props = Property.objects.filter(status='available')[:4]
            prop_links = [{'title': p.title, 'url': p.get_absolute_url(), 'price': p.formatted_price} for p in props]
            return {
                'ok': True,
                'reply': f"We have {Property.objects.filter(status='available').count()} verified plots available right now across Manipal, Udupi, Brahmavar, Saligrama, and Karkala.",
                'links': [{'label': 'View All Plots & Sites', 'url': '/plots/'}] + [{'label': f"{p['title']} ({p['price']})", 'url': p['url']} for p in prop_links],
                'is_fallback': False
            }

        if 'buy' in lower_msg or 'buyer' in lower_msg or 'looking to buy' in lower_msg:
            return {
                'ok': True,
                'reply': "You can explore all our verified residential plots or submit your specific requirements (preferred location, budget, plot size) on our Buyer Enquiry page.",
                'links': [
                    {'label': 'Open Buyer Enquiry Form', 'url': '/buy/'},
                    {'label': 'Browse All Available Plots', 'url': '/plots/'}
                ],
                'is_fallback': False
            }

        if 'sell' in lower_msg or 'list my land' in lower_msg or 'sell land' in lower_msg:
            return {
                'ok': True,
                'reply': "To sell your land or plot, please submit your property location, land area, and expected price on our 'Sell Your Land' page. Every listing is reviewed by our legal team before publishing.",
                'links': [
                    {'label': 'Submit Land on Sell Page', 'url': '/sell/'}
                ],
                'is_fallback': False
            }

        if 'contact' in lower_msg or 'phone' in lower_msg or 'call' in lower_msg or 'office' in lower_msg:
            return {
                'ok': True,
                'reply': "You can reach our senior property advisors directly at +91 98765 43210 or email enquiry@99squareproperties.com. Our office is located at 99Square Tower, Court Road, Udupi (Mon-Sat 9am-7pm).",
                'links': [
                    {'label': 'Contact Us Page', 'url': '/contact/'},
                    {'label': 'Call +91 98765 43210', 'url': 'tel:+919876543210'}
                ],
                'is_fallback': False
            }

        if 'project' in lower_msg or 'layout' in lower_msg:
            return {
                'ok': True,
                'reply': "Our major plotted layout projects include Green Valley Layout (Manipal), Riverside Residency (Brahmavar), and Coastal Palms Estate (Saligrama). All have wide asphalt/concrete roads and essential utilities.",
                'links': [
                    {'label': 'Explore Projects', 'url': '/projects/'}
                ],
                'is_fallback': False
            }

        # 2. Location / Property Search in Message
        locations = ['manipal', 'udupi', 'brahmavar', 'karkala', 'saligrama', 'kaup', 'ambagilu']
        for loc in locations:
            if loc in lower_msg:
                matching_props = Property.objects.filter(
                    status='available'
                ).filter(
                    Q(location__icontains=loc) | Q(locality__icontains=loc) | Q(title__icontains=loc)
                )[:3]

                if matching_props.exists():
                    p_links = [{'label': f"{p.title} - {p.formatted_price} ({p.formatted_area})", 'url': p.get_absolute_url()} for p in matching_props]
                    return {
                        'ok': True,
                        'reply': f"Here are verified plots currently available in {loc.title()}:",
                        'links': p_links + [{'label': f"View all plots in {loc.title()}", 'url': f"/plots/?location={loc}"}],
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

            # Exact phrase match
            if lower_msg in q_lower or q_lower in lower_msg:
                score += 15

            # Keyword matching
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
                    {'label': 'Browse All Plots', 'url': '/plots/'},
                    {'label': 'Speak with an Advisor', 'url': '/contact/'}
                ],
                'is_fallback': False
            }

        # 4. Safe Fallback / Handoff to human advisor
        fallback_reply = (
            "Thank you for your question. As per 99SquareProperties verified policy, specific legal, title, or pricing queries require review by our senior property team. "
            "Please submit a quick enquiry or call our advisory team at +91 98765 43210 so we can give you official, verified information."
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
                {'label': 'Submit Buyer Enquiry', 'url': '/buy/'},
                {'label': 'Contact Us Directly', 'url': '/contact/'},
                {'label': 'Browse Current Listings', 'url': '/plots/'}
            ],
            'is_fallback': True
        }
