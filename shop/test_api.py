# TEST-ONLY API, used by the frontend e2e tests (kelly-felder/e2e) to put the
# test database back into its initial state after a test.
#
# These endpoints are only registered when ENABLE_TEST_API=true, which only
# docker-compose.test.yml sets (see shop/urls.py). They need no login and
# delete data, so they must never be enabled in dev or production.

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.models import Order, OrderItem, Product, User


def _get_user(email):
    if not settings.ENABLE_TEST_API:
        raise Http404
    try:
        return User.objects.get(email=email.lower().strip())
    except User.DoesNotExist:
        raise Http404


def _delete_orders(user):
    """Deletes the user's orders and undoes what checkout did to the products
    (stock back up, sales volume back down), so the catalog is as seeded."""
    orders = Order.objects.filter(user=user)
    for item in OrderItem.objects.filter(order__in=orders):
        Product.objects.filter(pk=item.product_id).update(
            stock_count=F("stock_count") + item.quantity,
            sales_volume=F("sales_volume") - item.quantity,
        )
    deleted_orders = orders.count()
    orders.delete()
    return deleted_orders


class TestUserOrdersView(APIView):
    """TEST ONLY: deletes all orders of a user."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(exclude=True)
    def delete(self, request, email):
        user = _get_user(email)
        with transaction.atomic():
            deleted_orders = _delete_orders(user)
        return Response({"deletedOrders": deleted_orders})


class TestUserView(APIView):
    """TEST ONLY: deletes a user with their orders, cart, favorites and auth
    token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(exclude=True)
    def delete(self, request, email):
        user = _get_user(email)
        with transaction.atomic():
            _delete_orders(user)
            user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
