# 99SquareProperties — Web & Backend Application

> Built with **Django 6.1** matching the 99SquareProperties technical specification and visual layout.

---

## 🌟 Overview & Key Features

- **Brand Design System**: Customized `#0B3D2E` (Primary Deep Forest Green), `#1E7247` (Vibrant Emerald), `#F5F5E9` (Warm Sand/Cream), and `#D4AF37` (Gold Accent) with Poppins headings & Inter body typography.
- **Pin-to-Pin Visual Structure**: Exactly replicates the 11-screen blueprint from the specification image:
  1. **Home Page**: Hero with live backend search, trust strip, featured plots, layout preview, value proposition, buyer/seller CTA.
  2. **Plots & Sites**: Multi-facet filter sidebar (Location counts, Size in cents, Budget ranges), sorting, and pagination.
  3. **Property Details**: High-res gallery with thumbnail switcher, quick specs, overview, infrastructure checklist, title verification certificate, GPS coordinates representation, sticky enquiry box, and similar plots.
  4. **Projects / Layout Communities**: Plotted developments (Green Valley Layout, Riverside Residency, Coastal Palms Estate, Gateway Enclave) with direct inventory links.
  5. **Buy Page (Buyer Enquiry)**: Dedicated buyer requirements intake form with server validation, database lead storage, and email automation.
  6. **Sell Page (Seller Enquiry)**: Landowner intake form enforcing ownership self-declaration, document upload handling, privacy agreement, and mandatory admin review safeguards.
  7. **Invest in Land**: Real estate capital growth analysis, ROI comparison against other asset classes, and investor consultation desk.
  8. **About Us**: Verified company metrics (100+ plots sold, 500+ happy clients, 5+ ongoing projects), 4-tier title verification guarantee.
  9. **Contact Us**: Office details on Court Road, Udupi, phone (+91 98765 43210), email, inquiry form, and interactive map preview.
  10. **Blog & Insights**: Educational buying guides, RERA checklists, and coastal land market trends.
  11. **Admin Panel & Pipeline Management**: Custom dashboard matching Screen 11 with metrics cards, 30-day inbound enquiries trend chart, recent leads stream, pipeline status updater (New → Contacted → Qualified → Site Visit → Negotiation → Converted), subscriber broadcast desk, and FAQ editor.
- **Floating FAQ Chatbot**:
  - Live AI chatbot widget floating on all public pages.
  - Matches queries against approved FAQs and published property listings.
  - Quick action buttons ("Browse Plots", "Buy a Plot", "Sell My Property", "Project Details").
  - Graceful fallback to senior advisor contact when uncertain, preventing hallucination of sensitive legal/pricing data.
- **Email Automation System**:
  - Buyer Enquiry Acknowledgement (`emails/buyer_acknowledgement.html`)
  - Seller Land Submission Acknowledgement (`emails/seller_acknowledgement.html`)
  - Admin Alert on new lead arrival (`emails/admin_alert.html`)
  - Double Opt-In Email Subscription with single-use verification token link (`emails/subscription_confirmation.html`)
  - Safeguarded Property Update Broadcasts to **ACTIVE verified** subscribers only, with one-click unsubscribe links (`emails/property_update.html`).
- **Backend REST APIs**:
  - `GET /api/properties/`: Filterable published properties.
  - `GET /api/properties/<slug>/`: Detailed single property.
  - `POST /api/enquiries/buyer/`: Validate and save buyer lead + trigger emails.
  - `POST /api/enquiries/seller/`: Validate and save seller submission + trigger emails.
  - `POST /api/subscriptions/`: Register email as pending and send confirmation link.
  - `GET /api/subscriptions/confirm/`: Activate double opt-in subscriber.
  - `GET /api/subscriptions/unsubscribe/`: One-click unsubscribe.
  - `POST /api/chat/`: Chatbot query answering.

---

## 🚀 Getting Started

### 1. Requirements
- Python 3.10+ (Current: Python 3.12)
- Dependencies already installed (`django`, `pillow`, `whitenoise`)

### 2. Database & Seed Data
Migrations and rich initial seed data are pre-applied:
```bash
python manage.py migrate
python seed_data.py
```

### 3. Run Development Server
```bash
python manage.py runserver
```
Visit **`http://127.0.0.1:8000/`** in your browser.

---

## 🔐 Admin Credentials
- **Username**: `admin`
- **Password**: `admin123`
- **Email**: `admin@99squareproperties.com`

### Admin Panels:
- **Custom Screen 11 Dashboard**: `http://127.0.0.1:8000/dashboard/`
- **Django Core Admin**: `http://127.0.0.1:8000/admin/`

---

## 🧪 Running Automated QA Tests
All 12 acceptance test suites from Section 13 pass with 100% success:
```bash
python manage.py test
```
