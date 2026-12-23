from django.db import transaction
import re
from rest_framework import serializers
from .models import Order, OrderItem
from apps.catalog.models import Product


MAX_QUANTITY_PER_ITEM = 10
MAX_ITEMS_PER_ORDER = 20

class OrderItemWriteSerializer(serializers.Serializer):
    """Used when a customer submits a new order — just product id + quantity."""
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY_PER_ITEM)


class OrderItemReadSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "quantity", "price_at_purchase"]


class OrderCreateSerializer(serializers.ModelSerializer):
    items = OrderItemWriteSerializer(many=True, write_only=True)

    # Honeypot field — real users never see or fill this in.
    # Named to look tempting to a bot filling forms generically.
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "order_number", "full_name", "phone", "email",
            "econt_office", "shipping_address",
            "notes", "items", "website",
        ]
        read_only_fields = ["id", "order_number"]

    def validate_website(self, value):
        if value:
            # Silently-looking generic error — don't reveal this is a honeypot check.
            raise serializers.ValidationError("Unable to process request.")
        return value

    def validate_phone(self, value):
        if not re.match(r'^[0-9+\s\-]{6,20}$', value):
            raise serializers.ValidationError("Enter a valid phone number.")
        return value

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Order must contain at least one item.")
        if len(items) > MAX_ITEMS_PER_ORDER:
            raise serializers.ValidationError(f"An order cannot contain more than {MAX_ITEMS_PER_ORDER} distinct items.")
        product_ids = [item['product_id'] for item in items]
        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError("Duplicate products in the same order are not allowed. Combine their quantities instead.")
        return items

    def create(self, validated_data):
        validated_data.pop("website", None)  # Remove honeypot field
        items_data = validated_data.pop("items")

        with transaction.atomic():
            order = Order.objects.create(**validated_data)

            for item in items_data:
                try:
                    product = Product.objects.select_for_update().get(
                        pk=item["product_id"],
                        is_active=True,
                    )
                except Product.DoesNotExist:
                    raise serializers.ValidationError(
                        {"items": f"Product {item['product_id']} not found or unavailable."}
                    )

                requested_qty = item["quantity"]
                if product.stock_quantity < requested_qty:
                    raise serializers.ValidationError(
                        {
                            "items": (
                                f"Not enough stock for '{product.name}'. "
                                f"Available: {product.stock_quantity}, requested: {requested_qty}."
                            )
                        }
                    )

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=requested_qty,
                )

            order.refresh_from_db()

        return order


class OrderReadSerializer(serializers.ModelSerializer):
    items = OrderItemReadSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "order_number", "full_name", "phone", "email",
            "econt_office", "shipping_address", "econt_tracking_number",
            "status", "total_price", "notes", "items", "created_at",
        ]