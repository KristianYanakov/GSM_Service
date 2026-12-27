from django.contrib import admin
from .models import Category, Product, ProductImage, ProductSpec


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ["image", "alt_text", "is_primary", "order"]


class ProductSpecInline(admin.TabularInline):
    model = ProductSpec
    extra = 3
    fields = ["label", "value", "order"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        "name", "category", "product_type", "condition",
        "price", "stock_quantity", "is_featured", "is_active",
    ]
    list_filter = ["category", "product_type", "condition", "is_featured", "is_active"]
    list_editable = ["is_featured", "is_active"]
    search_fields = ["name", "short_description", "description"]
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductSpecInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "blurb"]
    prepopulated_fields = {"slug": ("name",)}