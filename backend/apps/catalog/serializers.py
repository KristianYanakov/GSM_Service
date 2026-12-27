from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductSpec


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "image", "blurb"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "is_primary", "order"]


class ProductSpecSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSpec
        fields = ["label", "value"]


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight version for listing many products (e.g. store grid)."""
    category = CategorySerializer(read_only=True)
    primary_image = serializers.SerializerMethodField()
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "category", "product_type",
            "condition", "condition_display", "short_description",
            "price", "warranty_months", "stock_quantity",
            "is_featured", "primary_image", "created_at",
        ]

    def get_primary_image(self, obj):
        images = list(obj.images.all())
        image = next((img for img in images if img.is_primary), images[0] if images else None)
        if image:
            return ProductImageSerializer(image, context=self.context).data
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    """Full version for a single product page — includes full gallery and specs."""
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    details = ProductSpecSerializer(source="specs", many=True, read_only=True)
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "category", "product_type",
            "condition", "condition_display", "short_description",
            "description", "price", "warranty_months", "stock_quantity",
            "is_featured", "images", "details", "created_at",
        ]