import uuid
from django.db import models
from django.utils.text import slugify
from django.urls import reverse

class BlogPost(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    category = models.CharField(max_length=100, default='Buying Guide')
    author = models.CharField(max_length=100, default='99Square Research Team')
    read_time = models.CharField(max_length=50, default='4 min read')
    summary = models.TextField(help_text="Short excerpt for card preview")
    content = models.TextField(help_text="Full blog post content (Markdown or HTML)")
    cover_image_url = models.CharField(max_length=500, blank=True)
    is_published = models.BooleanField(default=True, db_index=True)
    published_date_display = models.CharField(max_length=50, default='Mar 10, 2026')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('blog_detail', kwargs={'slug': self.slug})
