from rest_framework import generics
from .models import Service, ServiceCategory
from .serializers import ServiceSerializer, ServiceCategorySerializer
from rest_framework.permissions import AllowAny


class ServiceCategoryListView(generics.ListAPIView):
    queryset = ServiceCategory.objects.all()
    serializer_class = ServiceCategorySerializer
    pagination_class = None
    permission_classes = [AllowAny]


class ServiceListView(generics.ListAPIView):
    queryset = Service.objects.filter(is_active=True).select_related("category")
    serializer_class = ServiceSerializer
    pagination_class = None
    permission_classes = [AllowAny]

