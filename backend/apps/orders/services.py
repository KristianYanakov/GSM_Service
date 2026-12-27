from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

from apps.catalog.models import Product
from .models import Order, OrderItem
from .notifications import notify_new_order


class InsufficientStockError(Exception):
    pass


class ProductUnavailableError(Exception):
    pass


@transaction.atomic
def create_order(*, order_data: dict, items_data: list[dict]) -> Order:
    """Create an Order and its OrderItems atomically while locking product rows."""
    order = Order.objects.create(**order_data)

    for item in items_data:
        try:
            product = Product.objects.select_for_update().get(
                pk=item["product_id"],
                is_active=True,
            )
        except Product.DoesNotExist:
            raise ProductUnavailableError(
                f"Product {item['product_id']} not found or unavailable."
            )

        requested_qty = item["quantity"]
        if product.stock_quantity < requested_qty:
            raise InsufficientStockError(
                f"Not enough stock for '{product.name}'. "
                f"Available: {product.stock_quantity}, requested: {requested_qty}."
            )

        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=requested_qty,
        )

    order.refresh_from_db()
    transaction.on_commit(lambda: notify_new_order(order.pk))
    return order


@transaction.atomic
def cancel_order(order_id: int) -> Order:
    """Lock and cancel an order (validating the status transition and restoring stock via signal)."""
    order = Order.objects.select_for_update().get(pk=order_id)
    order.status = "cancelled"
    order.full_clean()
    order.save(update_fields=["status", "updated_at"])
    return order