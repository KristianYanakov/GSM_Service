from rest_framework import generics
from .models import ShopLocation, GalleryImage, ShopInfo
from .serializers import ShopLocationSerializer, GalleryImageSerializer, ShopInfoSerializer
from rest_framework.permissions import AllowAny
from django.http import Http404
class ShopLocationListView(generics.ListAPIView):
    queryset = ShopLocation.objects.all()
    serializer_class = ShopLocationSerializer
    pagination_class = None
    permission_classes = [AllowAny]

class GalleryImageListView(generics.ListAPIView):
    queryset = GalleryImage.objects.all().order_by("order")
    serializer_class = GalleryImageSerializer
    pagination_class = None
    permission_classes = [AllowAny]

class ShopInfoView(generics.RetrieveAPIView):
    """Singleton — always returns the one ShopInfo row, no pk needed in the URL."""
    serializer_class = ShopInfoSerializer
    permission_classes = [AllowAny]

    def get_object(self):
        obj = ShopInfo.objects.first()
        if obj is None:
            raise Http404("Shop info has not been configured yet.")
        return obj