import uuid
from django.db import models
from django.contrib.auth import get_user_model
from properties.models import Property

User = get_user_model()

class Buyer(models.Model):
    PURPOSE_CHOICES = [
        ('home_construction', 'Home Construction'),
        ('investment', 'Investment'),
        ('commercial', 'Commercial Development'),
        ('farm_house', 'Farm House / Weekend Retreat'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=25)
    preferred_location = models.CharField(max_length=150)
    budget_range = models.CharField(max_length=100)
    plot_size = models.CharField(max_length=100, blank=True)
    purpose = models.CharField(max_length=50, choices=PURPOSE_CHOICES, default='home_construction')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.preferred_location})"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        super().save(*args, **kwargs)


class Seller(models.Model):
    LAND_TYPE_CHOICES = [
        ('residential_plot', 'Residential Plot'),
        ('agricultural_land', 'Agricultural Land'),
        ('commercial_plot', 'Commercial Plot'),
        ('layout_parcel', 'Layout Parcel / Large Land'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=25)
    property_location = models.CharField(max_length=255, help_text="Locality, District, State, PIN")
    land_type = models.CharField(max_length=50, choices=LAND_TYPE_CHOICES, default='residential_plot')
    area = models.DecimalField(max_digits=12, decimal_places=2)
    area_unit = models.CharField(max_length=20, default='cents')
    expected_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    price_clarification = models.CharField(max_length=50, default='total', choices=[('total', 'Total Price'), ('per_unit', 'Per Unit Price')])
    ownership_declaration = models.BooleanField(default=False)
    document_file = models.FileField(upload_to='seller_documents/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Seller: {self.full_name} - {self.property_location}"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        super().save(*args, **kwargs)


class Enquiry(models.Model):
    TYPE_CHOICES = [
        ('buyer', 'Buyer Enquiry'),
        ('seller', 'Seller Enquiry'),
        ('general', 'General Contact / Site Visit'),
    ]

    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('site_visit', 'Site Visit Scheduled'),
        ('negotiation', 'In Negotiation'),
        ('converted', 'Converted (Deal Closed)'),
        ('not_proceeding', 'Not Proceeding'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enquiry_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='buyer', db_index=True)
    
    # Optional links to Buyer or Seller entities
    buyer = models.ForeignKey(Buyer, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    seller = models.ForeignKey(Seller, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    
    # Unified contact fields
    name = models.CharField(max_length=150)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=25)
    location = models.CharField(max_length=200, blank=True)
    budget = models.CharField(max_length=100, blank=True)
    plot_size = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)
    source = models.CharField(max_length=50, default='buyer_page')
    
    # Status Pipeline & Marketing
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='new', db_index=True)
    consent_marketing = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Enquiries'

    def __str__(self):
        return f"[{self.get_enquiry_type_display()}] {self.name} - {self.get_status_display()}"


class FollowUp(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name='follow_ups')
    admin_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    due_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    private_note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['due_at']

    def __str__(self):
        return f"Follow up for {self.enquiry.name} due {self.due_at.strftime('%Y-%m-%d %H:%M')}"
