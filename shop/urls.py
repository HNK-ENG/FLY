from django.urls import include, path
from rest_framework.routers import DefaultRouter

from shop.views import (
    CheckoutView,
    LoginView,
    MainCategoryViewSet,
    ProductViewSet,
    SignupView,
    VerifyView,
)

router = DefaultRouter()
router.register(r"categories", MainCategoryViewSet, basename="category")
router.register(r"products", ProductViewSet, basename="product")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/signup/", SignupView.as_view(), name="signup"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/verify/", VerifyView.as_view(), name="verify"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
]
