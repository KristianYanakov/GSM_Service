from decimal import Decimal
from django.urls import reverse
from rest_framework.test import APITestCase
from apps.catalog.models import Category, Product, ProductSpec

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

    def test_search_matches_name_description_and_category(self):
        cases_cat = Category.objects.create(name="Silicone Cases", slug="silicone-cases")
        Product.objects.create(
            category=cases_cat,
            product_type="accessory",
            name="MagSafe Bumper",
            slug="magsafe-bumper",
            description="Protective drop-tested shell for iPhone 15 Pro",
            price=Decimal("25.00"),
            stock_quantity=4,
            is_active=True,
        )
        url = reverse("product-list")

        # Multi-word search across name + description (case-insensitive)
        res = self.client.get(url, {"search": "iphone bumper"}).json()
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["results"][0]["slug"], "magsafe-bumper")

        # Search matching category name
        res_cat = self.client.get(url, {"search": "silicone"}).json()
        self.assertEqual(res_cat["count"], 1)

    def test_in_stock_filter_excludes_zero_stock_products(self):
        Product.objects.create(
            category=self.cat,
            product_type="phone",
            name="Sold Out Phone",
            slug="sold-out-phone",
            price=Decimal("499.00"),
            stock_quantity=0,
            is_active=True,
        )
        url = reverse("product-list")

        all_res = self.client.get(url).json()
        in_stock_res = self.client.get(url, {"in_stock": "true"}).json()

        self.assertEqual(all_res["count"], 16)
        self.assertEqual(in_stock_res["count"], 15)

    def test_search_and_in_stock_combine_cleanly(self):
        Product.objects.create(
            category=self.cat,
            product_type="phone",
            name="Galaxy S24 Ultra",
            slug="galaxy-s24-out",
            price=Decimal("999.00"),
            stock_quantity=0,
            is_active=True,
        )
        Product.objects.create(
            category=self.cat,
            product_type="phone",
            name="Galaxy S24",
            slug="galaxy-s24-in",
            price=Decimal("799.00"),
            stock_quantity=3,
            is_active=True,
        )
        res = self.client.get(
            reverse("product-list"), {"search": "galaxy", "in_stock": "true"}
        ).json()
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["results"][0]["slug"], "galaxy-s24-in")

    def test_featured_filter_returns_only_featured_products(self):
        p = Product.objects.get(slug="phone-1")
        p.is_featured = True
        p.save(update_fields=["is_featured"])

        res = self.client.get(reverse("product-list"), {"featured": "true"}).json()
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["results"][0]["slug"], "phone-1")
        self.assertTrue(res["results"][0]["is_featured"])

    def test_product_detail_returns_ordered_specs_condition_and_warranty(self):
        p = Product.objects.create(
            category=self.cat,
            product_type="phone",
            condition="refurbished",
            name="iPhone 14 Pro",
            slug="iphone-14-pro",
            short_description="Grade A refurbished with 96% battery health.",
            price=Decimal("649.00"),
            warranty_months=12,
            stock_quantity=2,
            is_active=True,
        )
        ProductSpec.objects.create(product=p, label="Storage", value="256 GB", order=2)
        ProductSpec.objects.create(product=p, label="Display", value="6.1\" OLED", order=1)

        res = self.client.get(reverse("product-detail", kwargs={"slug": p.slug})).json()
        self.assertEqual(res["condition"], "refurbished")
        self.assertEqual(res["condition_display"], "Refurbished")
        self.assertEqual(res["warranty_months"], 12)
        self.assertEqual(res["short_description"], "Grade A refurbished with 96% battery health.")
        self.assertEqual(
            res["details"],
            [
                {"label": "Display", "value": "6.1\" OLED"},
                {"label": "Storage", "value": "256 GB"},
            ],
        )