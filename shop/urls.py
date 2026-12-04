from django.urls import include, path
from rest_framework.routers import DefaultRouter

from shop.views import (
    CartItemDetailView,
    CartItemListView,
    CartMergeView,
    CartView,
    CheckoutView,
    FavoriteDetailView,
    FavoriteListView,
    FavoriteMergeView,
    LoginView,
    MainCategoryViewSet,
    ProductViewSet,
    SignupView,
    UserDetailView,
    UserOrdersView,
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
    path("users/", UserDetailView.as_view(), name="user-detail"),
    path("orders/", UserOrdersView.as_view(), name="user-orders"),
    path("favorites/", FavoriteListView.as_view(), name="favorite-list"),
    path("favorites/merge/", FavoriteMergeView.as_view(), name="favorite-merge"),
    path("favorites/<uuid:product_id>/", FavoriteDetailView.as_view(), name="favorite-detail"),
    path("cart/", CartView.as_view(), name="cart"),
    path("cart/merge/", CartMergeView.as_view(), name="cart-merge"),
    path("cart/items/", CartItemListView.as_view(), name="cart-item-list"),
    path("cart/items/<uuid:product_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
]
