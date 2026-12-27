import json
import logging
from urllib import request as urllib_request

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import Order

logger = logging.getLogger(__name__)


def _order_url(order: Order) -> str:
    return f"{settings.FRONTEND_URL}/order/{order.order_number}"


def _send_telegram_message(text: str) -> None:
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib_request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib_request.urlopen(req, timeout=5) as resp:
        resp.read()


def send_customer_order_confirmation(order: Order) -> None:
    if not order.email:
        return

    context = {
        "order": order,
        "items": list(order.items.select_related("product").all()),
        "order_url": _order_url(order),
    }
    subject = f"Order received (#{str(order.order_number)[:8]})"
    text_body = render_to_string("orders/emails/order_confirmation.txt", context)
    html_body = render_to_string("orders/emails/order_confirmation.html", context)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=False)


def send_customer_order_shipped(order: Order) -> None:
    if not order.email:
        return

    context = {
        "order": order,
        "order_url": _order_url(order),
    }
    subject = f"Your order has shipped (#{str(order.order_number)[:8]})"
    text_body = render_to_string("orders/emails/order_shipped.txt", context)
    html_body = render_to_string("orders/emails/order_shipped.html", context)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=False)


def send_shop_owner_new_order_alert(order: Order) -> None:
    items = list(order.items.select_related("product").all())
    text_body = render_to_string(
        "orders/emails/new_order_alert.txt",
        {"order": order, "items": items},
    )

    recipients = getattr(settings, "SHOP_NOTIFICATION_EMAILS", [])
    if recipients:
        try:
            msg = EmailMultiAlternatives(
                subject=f"[New Order #{order.pk}] {order.full_name} — {order.total_price} €",
                body=text_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=recipients,
            )
            msg.send(fail_silently=False)
        except Exception:
            logger.exception("Failed to send shop owner email alert for order #%s", order.pk)

    try:
        _send_telegram_message(text_body)
    except Exception:
        logger.exception("Failed to send Telegram alert for order #%s", order.pk)


def notify_new_order(order_id: int) -> None:
    """Safe entry point scheduled via transaction.on_commit after order creation."""
    order = Order.objects.prefetch_related("items__product").filter(pk=order_id).first()
    if not order:
        return

    try:
        send_customer_order_confirmation(order)
    except Exception:
        logger.exception("Failed to send customer confirmation email for order #%s", order.pk)

    send_shop_owner_new_order_alert(order)


def notify_order_shipped(order_id: int) -> None:
    """Safe entry point scheduled via transaction.on_commit when status becomes 'shipped'."""
    order = Order.objects.filter(pk=order_id).first()
    if not order:
        return

    try:
        send_customer_order_shipped(order)
    except Exception:
        logger.exception("Failed to send shipped email for order #%s", order.pk)