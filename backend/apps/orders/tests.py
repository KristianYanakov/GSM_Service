from datetime import timedelta
from decimal import Decimal
from io import StringIO

from unittest.mock import patch

from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APITestCase

from django.core.management import call_command
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core import mail
from django.test import override_settings

from apps.orders.views import OrderCreateThrottle
from apps.catalog.models import Category, Product
from apps.orders.models import Order, OrderItem
from apps.orders.serializers import MAX_ITEMS_PER_ORDER, MAX_QUANTITY_PER_ITEM

class OrderCreateThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_spoofed_x_forwarded_for_does_not_bypass_throttle(self):
        url = reverse("order-create")
        scope = getattr(OrderCreateThrottle, "scope", None)
        rates = {**(OrderCreateThrottle.THROTTLE_RATES or {})}
        if scope:
            rates[scope] = "3/hour"

        with patch.object(OrderCreateThrottle, "THROTTLE_RATES", rates):
            codes = [
                self.client.post(
                    url,
                    {},
                    format="json",
                    HTTP_X_FORWARDED_FOR=f"10.0.0.{i}, 203.0.113.5",
                ).status_code
                for i in range(5)
            ]

        self.assertEqual(codes, [400, 400, 400, 429, 429])

class OrderInventoryProtectionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(name="Phones", slug="phones")
        self.product = Product.objects.create(
            category=self.category,
            product_type="phone",
            name="Test Phone",
            slug="test-phone",
            price=Decimal("500.00"),
            stock_quantity=50,
            is_active=True
        )
        self.url=reverse("order-create")
        self.base_payload = {
            "full_name": "Ivan Petrov",
            "phone": "0881234567",
            "econt_office": "Sofia - Mladost 4",
            "website": "",
        }

    def test_rejects_quantity_above_max(self):
        payload = {
            **self.base_payload,
            "items": [{"product_id": self.product.id, "quantity": MAX_QUANTITY_PER_ITEM + 1}],
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 50)

    def test_rejects_duplicate_product_ids(self):
        payload = {
            **self.base_payload,
            "items": [
                {"product_id": self.product.id, "quantity": 5},
                {"product_id": self.product.id, "quantity": 5},
            ],
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 50)

    def test_rejects_too_many_distinct_items(self):
        items = [{"product_id": i + 1, "quantity": 1} for i in range(MAX_ITEMS_PER_ORDER + 1)]
        payload = {**self.base_payload, "items": items}
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)

    def test_cancel_stale_orders_restores_stock_and_skips_recent_or_confirmed(self):
        # 1. Stale pending order (72h old) -> SHOULD be cancelled & stock restored
        stale = Order.objects.create(full_name="Old Pending", phone="0881111111", status="pending")
        OrderItem.objects.create(order=stale, product=self.product, quantity=3)
        Order.objects.filter(pk=stale.pk).update(created_at=timezone.now() - timedelta(hours=72))

        # 2. Recent pending order (1h old) -> should NOT be cancelled
        recent = Order.objects.create(full_name="New Pending", phone="0882222222", status="pending")
        OrderItem.objects.create(order=recent, product=self.product, quantity=2)

        # 3. Old confirmed order (72h old) -> should NOT be cancelled
        confirmed = Order.objects.create(full_name="Old Confirmed", phone="0883333333", status="confirmed")
        OrderItem.objects.create(order=confirmed, product=self.product, quantity=4)
        Order.objects.filter(pk=confirmed.pk).update(created_at=timezone.now() - timedelta(hours=72))

        # Stock should currently be 50 - 3 - 2 - 4 = 41
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 41)

        out = StringIO()
        call_command("cancel_stale_orders", "--hours", "48", stdout=out)

        stale.refresh_from_db()
        recent.refresh_from_db()
        confirmed.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(stale.status, "cancelled")
        self.assertEqual(recent.status, "pending")
        self.assertEqual(confirmed.status, "confirmed")
        self.assertEqual(self.product.stock_quantity, 44)  # 41 + 3 restored

    def test_order_detail_masks_and_omits_pii(self):
        order = Order.objects.create(
            full_name="Ivan Petrov",
            phone="088 123 4567",
            email="ivan@example.com",
            shipping_address="ul. Vitosha 100, ap. 5",
            notes="Gate code 1234",
        )
        OrderItem.objects.create(order=order, product=self.product, quantity=1)

        url = reverse("order-detail", kwargs={"order_number": order.order_number})
        res = self.client.get(url)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["customer_name"], 'Ivan P.')
        self.assertEqual(data["phone_masked"], "•••••••567")
        self.assertEqual(data["delivery_summary"], "Econt Delivery to Address")
        # Sensitive fields should not be present in the response
        for forbidden in ("full_name", "phone", "email", "shipping_address", "notes"):
            self.assertNotIn(forbidden, data)

    def test_rejects_invalid_phone_numbers(self):
        for bad_phone in ("++++++", "------", "000000", "088 12"):
            payload = {
                **self.base_payload,
                "phone": bad_phone,
                "items": [{"product_id": self.product.id, "quantity": 1}],
            }
            res = self.client.post(self.url, payload, format="json")
            self.assertEqual(res.status_code, 400, f"Expected 400 for phone={bad_phone!r}")

    def test_normalize_valid_bg_phone_to_e164(self):
        payload = {
            **self.base_payload,
            "phone": "088 123 4567",
            "items" : [{"product_id": self.product.id, "quantity": 1}],
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 201)
        order = Order.objects.get(order_number=res.json()["order_number"])
        self.assertEqual(order.phone, "+359881234567")

    def test_rejects_order_without_delivery_info(self):
        payload = {
            **self.base_payload,
            "econt_office": "",
            "shipping_address": "",
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)

    def test_rejects_oversized_notes_and_short_name(self):
        # notes over 1000 chars
        payload = {
            **self.base_payload,
            "notes": "x" * 1001,
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 400)

        # Full name under 3 chars
        payload = {
            **self.base_payload,
            "full_name": "Iv",
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 400)

    def test_switching_product_on_order_item_updates_price_and_total(self):
        expensive = Product.objects.create(
            category=self.category, product_type="phone", name="Flagship",
            slug="flagship", price=Decimal("900.00"), stock_quantity=10, is_active=True,
        )
        order = Order.objects.create(full_name="Ivan Petrov", phone="+359881234567")
        item = OrderItem.objects.create(order=order, product=self.product, quantity=1)
        order.refresh_from_db()
        self.assertEqual(order.total_price, Decimal("500.00"))

        # Switch item to the 900.00 product
        item.product = expensive
        item.save()
        order.refresh_from_db()
        self.assertEqual(item.price_at_purchase, Decimal("900.00"))
        self.assertEqual(order.total_price, Decimal("900.00"))

    def test_order_item_clean_blocks_negative_stock(self):
        order = Order.objects.create(full_name="Ivan Petrov", phone="+359881234567")
        item = OrderItem(order=order, product=self.product, quantity=999)
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_status_transitions_block_invalid_and_allow_valid_flow(self):
        order = Order.objects.create(full_name="Ivan Petrov", phone="+359881234567", status="pending")
        OrderItem.objects.create(order=order, product=self.product, quantity=1)

        # Valid progression: pending -> confirmed -> shipped -> delivered -> paid
        for next_status in ("confirmed", "shipped", "delivered", "paid"):
            order.status = next_status
            order.full_clean()
            order.save()

        # Invalid: cannot cancel a paid order
        order.status = "cancelled"
        with self.assertRaises(ValidationError):
            order.full_clean()

    @override_settings(SHOP_NOTIFICATION_EMAILS=["owner@shop.bg"], FRONTEND_URL="https://shop.bg")
    def test_order_creation_sends_customer_and_owner_emails(self):
        payload = {
            **self.base_payload,
            "email": "ivan@example.com",
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(self.url, payload, format="json")

        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(mail.outbox), 2)
        customer_mail, owner_mail = mail.outbox
        self.assertEqual(customer_mail.to, ["ivan@example.com"])
        self.assertIn(f"https://shop.bg/order/{res.json()['order_number']}", customer_mail.body)
        self.assertEqual(owner_mail.to, ["owner@shop.bg"])
        self.assertIn("Ivan Petrov", owner_mail.body)

    @override_settings(SHOP_NOTIFICATION_EMAILS=["owner@shop.bg"])
    def test_order_without_email_sends_only_owner_alert(self):
        payload = {
            **self.base_payload,
            "email": "",
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(self.url, payload, format="json")

        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["owner@shop.bg"])

    @override_settings(FRONTEND_URL="https://shop.bg")
    def test_shipping_order_sends_shipped_email_with_tracking_number(self):
        order = Order.objects.create(
            full_name="Ivan Petrov",
            phone="+359881234567",
            email="ivan@example.com",
            status="confirmed",
        )
        OrderItem.objects.create(order=order, product=self.product, quantity=1)
        mail.outbox.clear()

        with self.captureOnCommitCallbacks(execute=True):
            order.status = "shipped"
            order.econt_tracking_number = "108001234567"
            order.save()

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ivan@example.com"])
        self.assertIn("108001234567", mail.outbox[0].body)

    @override_settings(SHOP_NOTIFICATION_EMAILS=["owner@shop.bg"])
    @patch("apps.orders.notifications.EmailMultiAlternatives.send", side_effect=RuntimeError("SMTP down"))
    def test_email_failure_does_not_break_checkout(self, _mock_send):
        payload = {
            **self.base_payload,
            "email": "ivan@example.com",
            "items": [{"product_id": self.product.id, "quantity": 1}],
        }
        with self.assertLogs("apps.orders.notifications", level="ERROR") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                res = self.client.post(self.url, payload, format="json")

        self.assertEqual(res.status_code, 201)
        self.assertTrue(Order.objects.filter(order_number=res.json()["order_number"]).exists())
        self.assertEqual(len(logs.output), 2)

class EcontOfficeTests(APITestCase):
    SAMPLE_ECONT_RESPONSE = {
        "offices": [
            {
                "code": "1084",
                "name": "София Младост 4",
                "nameEn": "Sofia Mladost 4",
                "isAPS": False,
                "address": {
                    "city": {"name": "СОФИЯ", "nameEn": "SOFIA"},
                    "fullAddress": "гр. София, ж.к. Младост 4, бл. 412",
                    "fullAddressEn": "Sofia, Mladost 4, bl. 412",
                },
            },
            {
                "code": "4001",
                "name": "Пловдив Център",
                "nameEn": "Plovdiv Center",
                "isAPS": True,
                "address": {
                    "city": {"name": "ПЛОВДИВ", "nameEn": "PLOVDIV"},
                    "fullAddress": "гр. Пловдив, ул. Главна 10",
                    "fullAddressEn": "Plovdiv, Glavna St 10",
                },
            },
        ]
    }

    def setUp(self):
        cache.clear()
        self.url = reverse("econt-office-list")

    @patch("apps.orders.econt.urllib_request.urlopen")
    def test_searches_offices_bilingually_and_caches_result(self, mock_urlopen):
        import json
        from unittest.mock import MagicMock

        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(self.SAMPLE_ECONT_RESPONSE).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        # 1. Latin search
        res_en = self.client.get(self.url, {"search": "mladost"})
        self.assertEqual(res_en.status_code, 200)
        self.assertEqual(res_en.json()["total"], 1)
        self.assertEqual(res_en.json()["offices"][0]["code"], "1084")

        # 2. Cyrillic search — should hit cache, NOT urlopen again!
        res_bg = self.client.get(self.url, {"search": "пловдив"})
        self.assertEqual(res_bg.status_code, 200)
        self.assertEqual(res_bg.json()["offices"][0]["code"], "4001")
        self.assertTrue(res_bg.json()["offices"][0]["is_aps"])
        self.assertEqual(mock_urlopen.call_count, 1)

    @patch("apps.orders.econt.urllib_request.urlopen", side_effect=TimeoutError("timed out"))
    def test_returns_503_when_econt_unreachable(self, _mock_urlopen):
        res = self.client.get(self.url, {"search": "sofia"})
        self.assertEqual(res.status_code, 503)
