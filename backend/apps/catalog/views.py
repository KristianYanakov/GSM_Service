from rest_framework import generics
from rest_framework.filters import OrderingFilter
from .models import Product, Category
from .serializers import ProductListSerializer, ProductDetailSerializer, CategorySerializer
from rest_framework.permissions import AllowAny


class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None
    permission_classes = [AllowAny]


class ProductListView(generics.ListAPIView):
    serializer_class = ProductListSerializer
    filter_backends = [OrderingFilter]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at", "-id"]  # default: newest first
    permission_classes = [AllowAny]

    def paginate_queryset(self, queryset):
        # When fetching specific cart items by ID, return all of them (capped at 50 below)
        if self.request.query_params.get("ids"):
            return None
        return super().paginate_queryset(queryset)

    def get_queryset(self):
        queryset = (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .prefetch_related("images")
        )
        ids_param = self.request.query_params.get("ids")
        if ids_param:
            id_list = [int(x) for x in ids_param.split(",") if x.strip().isdigit()][:50]
            return queryset.filter(pk__in=id_list)

        category_slug = self.request.query_params.get("category")
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        product_type = self.request.query_params.get("type")
        if product_type:
            queryset = queryset.filter(product_type=product_type)

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"
    permission_classes = [AllowAny]
