import uuid
from django.db import models
from django.utils.text import slugify
from django.urls import reverse

class Project(models.Model):
    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    location = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ongoing')
    cover_image_url = models.CharField(max_length=500, blank=True)
    total_plots = models.IntegerField(default=50)
    available_plots = models.IntegerField(default=20)
    approvals = models.CharField(max_length=255, default='DTCP Approved, RERA Registered')
    features = models.JSONField(default=list, blank=True, help_text="List of project amenities/features")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "project"
            unique_slug = base_slug
            num = 1
            while Project.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('project_detail', kwargs={'slug': self.slug})


class Property(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft (Pending Review)'),
        ('available', 'Available (Published)'),
        ('on_hold', 'On Hold'),
        ('sold', 'Sold'),
        ('archived', 'Archived'),
    ]

    TYPE_CHOICES = [
        ('residential', 'Residential Plot'),
        ('commercial', 'Commercial Plot'),
        ('agricultural', 'Agricultural Land'),
        ('investment', 'Investment Plot'),
        ('corner_plot', 'Corner Plot'),
    ]

    FACING_CHOICES = [
        ('East', 'East'),
        ('West', 'West'),
        ('North', 'North'),
        ('South', 'South'),
        ('North-East', 'North-East'),
        ('North-West', 'North-West'),
        ('South-East', 'South-East'),
        ('South-West', 'South-West'),
    ]

    AREA_UNIT_CHOICES = [
        ('cents', 'Cents'),
        ('sq.ft', 'Sq.Ft'),
        ('acres', 'Acres'),
        ('guntas', 'Guntas'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name='properties')
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    property_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='residential')
    
    # Location fields
    location = models.CharField(max_length=200, help_text="e.g. Manipal, Udupi")
    locality = models.CharField(max_length=100, default='Manipal')
    district = models.CharField(max_length=100, default='Udupi')
    state = models.CharField(max_length=100, default='Karnataka')
    pin_code = models.CharField(max_length=20, default='576104')
    
    # Area & Price
    area = models.DecimalField(max_digits=10, decimal_places=2, help_text="Numeric area e.g. 6.00")
    area_unit = models.CharField(max_length=20, choices=AREA_UNIT_CHOICES, default='cents')
    price_inr = models.DecimalField(max_digits=14, decimal_places=2, help_text="Total price in INR")
    price_per_unit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    # Specifications
    facing = models.CharField(max_length=20, choices=FACING_CHOICES, default='East')
    road_width = models.CharField(max_length=50, default='30 ft Road')
    boundary_wall = models.BooleanField(default=True)
    
    # Descriptions & Bullet points
    description = models.TextField()
    features = models.JSONField(default=list, blank=True, help_text="List of feature strings")
    highlights = models.JSONField(default=list, blank=True, help_text="Key highlights list")
    
    # Approvals & Legal
    approval_status = models.CharField(max_length=200, default='RERA Approved, DTCP, Ready to Register')
    rera_number = models.CharField(max_length=100, blank=True)
    clear_title_evidence = models.CharField(max_length=255, default='Verified 30-year Encumbrance Certificate & Title Deeds')
    legal_reviewer = models.CharField(max_length=100, default='Senior Legal Counsel')
    verified_date = models.DateField(null=True, blank=True)

    # Status & Flags
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', db_index=True)
    featured = models.BooleanField(default=False, db_index=True)
    cover_image_url = models.CharField(max_length=500, blank=True)

    # Geo Map Coordinates
    map_latitude = models.DecimalField(max_digits=9, decimal_places=6, default=13.340881)
    map_longitude = models.DecimalField(max_digits=9, decimal_places=6, default=74.742142)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-featured', '-created_at']
        verbose_name_plural = 'Properties'
        indexes = [
            models.Index(fields=['status', 'location']),
            models.Index(fields=['price_inr']),
            models.Index(fields=['area']),
        ]

    def __str__(self):
        return f"{self.title} ({self.location})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            unique_slug = base_slug
            num = 1
            while Property.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('property_detail', kwargs={'slug': self.slug})

    @property
    def formatted_price(self):
        """Returns Indian formatted currency like ₹ 42 Lakhs or ₹ 1.25 Cr"""
        amount = float(self.price_inr)
        if amount >= 10000000:
            cr = amount / 10000000
            return f"₹ {cr:.2f} Cr".rstrip('0').rstrip('.')
        elif amount >= 100000:
            lakhs = amount / 100000
            return f"₹ {lakhs:g} Lakhs"
        else:
            return f"₹ {amount:,.0f}"

    @property
    def formatted_price_full(self):
        return f"₹ {int(self.price_inr):,}"

    @property
    def formatted_area(self):
        return f"{float(self.area):g} {self.get_area_unit_display()}"


class PropertyImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property_obj = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='images')
    image_file = models.ImageField(upload_to='properties/', blank=True, null=True)
    image_url = models.CharField(max_length=500, blank=True)
    alt_text = models.CharField(max_length=255, default='Plot site view')
    sort_order = models.IntegerField(default=0)
    is_cover = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'created_at']

    def __str__(self):
        return f"Image for {self.property_obj.title} ({self.sort_order})"

    @property
    def get_url(self):
        if self.image_file:
            return self.image_file.url
        return self.image_url


class PropertyDocument(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property_obj = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=200)
    document_type = models.CharField(max_length=100, default='RERA Certificate')
    verified_by = models.CharField(max_length=100, default='Legal Advisory Panel')
    verification_date = models.DateField(auto_now_add=True)
    is_verified = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.property_obj.title}"
