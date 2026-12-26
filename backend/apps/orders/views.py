from rest_framework import generics
from .models import Order
from .serializers import OrderCreateSerializer, OrderReadSerializer
from rest_framework.throttling import AnonRateThrottle
from rest_framework.permissions import AllowAny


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

