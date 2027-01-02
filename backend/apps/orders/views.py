from rest_framework import generics, status
from .models import Order
from .serializers import OrderCreateSerializer, OrderReadSerializer
from rest_framework.throttling import AnonRateThrottle
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .econt import EcontUnavailableError, search_econt_offices

class OrderCreateThrottle(AnonRateThrottle):
    scope = "order_create"


class OrderCreateView(generics.CreateAPIView):
    """Public endpoint — customer submits an order from the checkout page."""
    queryset = Order.objects.all()
    serializer_class = OrderCreateSerializer
    throttle_classes = [OrderCreateThrottle]
    permission_classes = [AllowAny]

class OrderDetailThrottle(AnonRateThrottle):
    scope = "order_detail"

class OrderDetailView(generics.RetrieveAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderReadSerializer
    lookup_field = "order_number"
    lookup_url_kwarg = "order_number"
    throttle_classes = [OrderDetailThrottle]
    permission_classes = [AllowAny]

class EcontOfficeThrottle(AnonRateThrottle):
    scope = "econt_offices"

class EcontOfficeListView(APIView):
    """Public endpoint — cached searchable list of Bulgarian Econt offices."""
    permission_classes = [AllowAny]
    throttle_classes = [EcontOfficeThrottle]

    def get(self, request):
        query = request.query_params.get("search", "")[:100]
        city = request.query_params.get("city", "")[:100]
        try:
            result = search_econt_offices(query=query, city=city, limit=25)
        except EcontUnavailableError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(result)

