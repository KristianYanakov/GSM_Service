from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from apps.core.models import TimeStampedModel
from apps.core.validators import validate_image_size


class Category(TimeStampedModel):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
        validators=[validate_image_size],
        help_text="Homepage category tile image",
    )
    blurb = models.CharField(
        max_length=120,
        blank=True,
        help_text="Short tagline on homepage tile, e.g. 'New & refurbished'",
    )

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    PRODUCT_TYPE_CHOICES = [
        ("phone", "Phone"),
        ("accessory", "Accessory"),
    ]
    CONDITION_CHOICES = [
        ("new", "New"),
        ("refurbished", "Refurbished"),
        ("used", "Used"),
    ]

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPE_CHOICES)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default="new")
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    short_description = models.CharField(
        max_length=250,
        blank=True,
        help_text="1-2 sentence summary shown next to the price",
    )
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    warranty_months = models.PositiveSmallIntegerField(
        default=24,
        help_text="Warranty in months (use 0 for no warranty)",
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(
        default=False,
        help_text="Show in 'Popular this week' on the homepage",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name


class ProductImage(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/", validators=[validate_image_size])
    alt_text = models.CharField(max_length=200, blank=True, help_text="Describe the image for accessibility/SEO")
    is_primary = models.BooleanField(default=False, help_text="Main image shown in listings")
    order = models.PositiveIntegerField(default=0, help_text="Controls gallery display order")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Image for {self.product.name}"

    def save(self, *args, **kwargs):
        # Ensure only one primary image per product
        if self.is_primary:
            ProductImage.objects.filter(product=self.product, is_primary=True).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)


class ProductSpec(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specs")
    label = models.CharField(max_length=100, help_text="e.g. 'Display', 'Storage', 'Battery Health'")
    value = models.CharField(max_length=200, help_text="e.g. '6.7\" OLED 120Hz', '256 GB', '98%'")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.label}: {self.value}"