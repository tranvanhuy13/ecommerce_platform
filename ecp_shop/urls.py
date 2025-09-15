from django.urls import path
from rest_framework.routers import DefaultRouter

from ecp_shop.views import ShopViewSet


router = DefaultRouter()
router.register(r"shops", ShopViewSet, basename="shop")
urlpatterns = router.urls
