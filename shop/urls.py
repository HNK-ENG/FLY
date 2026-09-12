from django.urls import include, path
from rest_framework.routers import DefaultRouter

from shop.views import MainCategoryViewSet, ProductViewSet

router = DefaultRouter()
router.register(r"categories", MainCategoryViewSet, basename="category")
router.register(r"products", ProductViewSet, basename="product")

urlpatterns = [
    path("", include(router.urls)),
]
