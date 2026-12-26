from decimal import Decimal
from django.urls import reverse
from rest_framework.test import APITestCase
from apps.catalog.models import Category, Product


class CatalogPaginationAndOrderingTests(APITestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="Phones", slug="phones")
        # Create 15 products with distinct prices so we span 2 pages (PAGE_SIZE = 12)
        for i in range(1, 16):
            Product.objects.create(
                category=self.cat,
                product_type="phone",
                name=f"Phone {i}",
                slug=f"phone-{i}",
                price=Decimal(str(1000 - i * 10)),  # Phone 15 is cheapest (850), Phone 1 is 990
                stock_quantity=5,
                is_active=True,
            )

    def test_products_paginate_across_multiple_pages(self):
        url = reverse("product-list")
        p1 = self.client.get(url, {"page": 1}).json()
        p2 = self.client.get(url, {"page": 2}).json()

        self.assertEqual(p1["count"], 15)
        self.assertEqual(len(p1["results"]), 12)
        self.assertEqual(len(p2["results"]), 3)

    def test_products_sort_by_price_across_entire_catalog(self):
        url = reverse("product-list")
        res = self.client.get(url, {"ordering": "price"}).json()
        prices = [Decimal(p["price"]) for p in res["results"]]
        self.assertEqual(prices, sorted(prices))
        self.assertEqual(prices[0], Decimal("850.00"))  # cheapest product is first

    def test_categories_are_not_paginated(self):
        for i in range(14):
            Category.objects.create(name=f"Cat {i}", slug=f"cat-{i}")
        res = self.client.get(reverse("category-list"))
        self.assertEqual(res.status_code, 200)
        self.assertIsInstance(res.json(), list)
        self.assertEqual(len(res.json()), 15)

    def test_products_filter_by_ids_returns_only_active_matches(self):
        inactive = Product.objects.create(
            category=self.cat, product_type="phone", name="Hidden", slug="hidden",
            price=Decimal("130.00"), stock_quantity=5, is_active=False,
        )
        p1 = Product.objects.get(slug="phone-1")
        p2 = Product.objects.get(slug="phone-2")
        res = self.client.get(reverse("product-list"), {"ids": f"{p1.id},{p2.id},{inactive.id},abc"})
        self.assertEqual(res.status_code, 200)
        returned_ids = {p["id"] for p in res.json()}
        self.assertEqual(returned_ids, {p1.id, p2.id})

    def test_product_list_avoids_n_plus_one_queries(self):
        # 15 products exist from setUp (12 returned on page 1):
        # Query 1: COUNT(*) for pagination
        # Query 2: SELECT products JOIN category (select_related)
        # Query 3: SELECT product_images WHERE product_id IN (...) (prefetch_related)

        with self.assertNumQueries(3):
            res = self.client.get(reverse("product-list"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["results"]), 12)