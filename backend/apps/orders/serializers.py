from django.db import transaction
import re
from rest_framework import serializers
from .models import Order, OrderItem
from apps.catalog.models import Product

import phonenumbers

MAX_QUANTITY_PER_ITEM = 10
MAX_ITEMS_PER_ORDER = 20

def mask_name(full_name: str) -> str:
    """Ivan Petrov -> Ivan P"""

    parts = full_name.strip().split()
    if not parts:
        return ("")
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} {parts[-1][0]}."

def mask_phone(phone: str) -> str:
    """0888 123 4567 -> •••••••567 keep the last 3 digits"""
    digits = re.sub(r"\D", "", phone)
    if len(digits) <= 3:
        return "•••"
    return "•" * (len(digits) - 3) + digits[-3:]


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

    full_name = serializers.CharField(min_length=3, max_length=150)
    econt_office = serializers.CharField(required=False, allow_blank=True, max_length=200)
    shipping_address = serializers.CharField(required=False, allow_blank=True, max_length=500)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    # Honeypot field — real users never see or fill this in.
    website = serializers.CharField(required=False, allow_blank=True, max_length=200,write_only=True)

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
        try:
            parsed = phonenumbers.parse(value, "BG")
        except phonenumbers.NumberParseException:
            raise serializers.ValidationError("Enter a valid Bulgarian phone number.")

        if not phonenumbers.is_valid_number(parsed):
            raise serializers.ValidationError("Enter a valid Bulgarian phone number.")

        # Normalize to E.164 (e.g. "088 123 4567" -> "+359881234567")
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Order must contain at least one item.")
        if len(items) > MAX_ITEMS_PER_ORDER:
            raise serializers.ValidationError(f"An order cannot contain more than {MAX_ITEMS_PER_ORDER} distinct items.")
        product_ids = [item['product_id'] for item in items]
        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError("Duplicate products in the same order are not allowed. Combine their quantities instead.")
        return items

    def validate(self, attrs):
        econt_office = attrs.get("econt_office", "").strip()
        shipping_address = attrs.get("shipping_address", "").strip()
        if not econt_office and not shipping_address:
            raise serializers.ValidationError({"econt_office": "Provide either an Econt office or a shipping address."})
        return attrs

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
    customer_name = serializers.SerializerMethodField()
    phone_masked = serializers.SerializerMethodField()
    delivery_summary = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "order_number",
            "customer_name",
            "phone_masked",
            "delivery_summary",
            "econt_tracking_number",
            "status",
            "total_price",
            "items",
            "created_at",
        ]

    def get_customer_name(self, obj):
        return mask_name(obj.full_name)

    def get_phone_masked(self, obj):
        return mask_phone(obj.phone)

    def get_delivery_summary(self, obj):
        if obj.econt_office:
            return f"Econt Office: {obj.econt_office}"
        if obj.shipping_address:
            return "Econt Delivery to Address"
        return "Econt Delivery"