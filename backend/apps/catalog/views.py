from rest_framework import generics
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from .models import Product, Category
from .serializers import ProductListSerializer, ProductDetailSerializer, CategorySerializer


class SafeSearchFilter(SearchFilter):
    """Cap search terms to prevent overly broad multi-clause LIKE queries."""

    def get_search_terms(self, request):
        terms = super().get_search_terms(request)
        return [term[:50] for term in terms[:6]]


class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None
    permission_classes = [AllowAny]


class ProductListView(generics.ListAPIView):
    serializer_class = ProductListSerializer
    filter_backends = [SafeSearchFilter, OrderingFilter]
    search_fields = ["name", "description", "category__name"]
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

        in_stock = self.request.query_params.get("in_stock")
        if in_stock and in_stock.lower() in ("true", "1", "yes"):
            queryset = queryset.filter(stock_quantity__gt=0)

        featured = self.request.query_params.get("featured")
        if featured and featured.lower() in ("true", "1", "yes"):
            queryset = queryset.filter(is_featured=True)

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images", "specs")
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"
    permission_classes = [AllowAny]