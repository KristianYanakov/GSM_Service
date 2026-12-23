from unittest.mock import patch

from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.orders.views import OrderCreateThrottle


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