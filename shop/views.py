import uuid
from decimal import Decimal, InvalidOperation
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.core import signing
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from shop import auth_service
from shop.models import MainProductCategory, Order, OrderItem, Product, SubProductCategory, User
from shop.pagination import ProductPagination, StandardResultsSetPagination
from shop.serializers import (
    CheckoutSerializer,
    LoginLinkResponseSerializer,
    LoginSerializer,
    MainProductCategorySerializer,
    OrderSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    SignupSerializer,
    SubProductCategorySerializer,
    VerifyResponseSerializer,
    VerifySerializer,
)
from shop import services



class MainCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MainProductCategory.objects.all()
    serializer_class = MainProductCategorySerializer

    @action(detail=True, methods=["get"], url_path="subcategories")
    def subcategories(self, request, pk=None):
        category = self.get_object()
        subcategories = SubProductCategory.objects.filter(main_category=category)
        serializer = SubProductCategorySerializer(subcategories, many=True)
        return Response(serializer.data)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.active().select_related("sub_category__main_category")
    pagination_class = ProductPagination

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    def get_queryset(self):
        return self.queryset.all()

    @extend_schema(
        parameters=[
            OpenApiParameter(name='category', description='Category ID (UUID)', required=False, type=str),
            OpenApiParameter(name='subcategory', description='Subcategory ID (UUID)', required=False, type=str),
            OpenApiParameter(name='priceRange', description='Price range in min|max format (e.g. 2.59|50.37)', required=False, type=str),
            OpenApiParameter(name='sortBy', description='Sort by: price, createdDate, salesVolume, name', required=False, type=str),
            OpenApiParameter(name='sortOrder', description='Sort order: asc, desc', required=False, type=str),
            OpenApiParameter(name='page', description='Required page number (starts at 1)', required=True, type=int),
        ]
    )
    def list(self, request, *args, **kwargs):
        category_id = request.query_params.get("category")
        subcategory_id = request.query_params.get("subcategory")
        if not category_id and not subcategory_id:
            return Response(
                {"error": True, "message": "Either 'category' or 'subcategory' query parameter must be provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        page_param = request.query_params.get("page")
        if not page_param:
            return Response(
                {"error": True, "message": "Query parameter 'page' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            page_num = int(page_param)
            if page_num < 1:
                raise ValueError()
        except ValueError:
            return Response(
                {"error": True, "message": "Query parameter 'page' must be a positive integer starting from 1."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = self.get_queryset()

        if subcategory_id:
            queryset = queryset.filter(sub_category_id=subcategory_id)
        elif category_id:
            queryset = queryset.filter(sub_category__main_category_id=category_id)

        price_range = request.query_params.get("priceRange")
        if price_range:
            parts = price_range.split('|')
            if len(parts) == 2:
                min_str, max_str = parts[0].strip(), parts[1].strip()
                if min_str:
                    try:
                        queryset = queryset.filter(price__gte=Decimal(min_str))
                    except (ValueError, InvalidOperation):
                        return Response(
                            {"error": True, "message": "Invalid minimum price value."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                if max_str:
                    try:
                        queryset = queryset.filter(price__lte=Decimal(max_str))
                    except (ValueError, InvalidOperation):
                        return Response(
                            {"error": True, "message": "Invalid maximum price value."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
            else:
                return Response(
                    {"error": True, "message": "Query parameter 'priceRange' must be in 'min|max' format."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        sort_by = request.query_params.get("sortBy")
        sort_order = request.query_params.get("sortOrder", "asc")

        if sort_order not in ("asc", "desc"):
            return Response(
                {"error": True, "message": "Query parameter 'sortOrder' must be 'asc' or 'desc'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if sort_by:
            sort_mapping = {
                "price": "price",
                "createdDate": "created_date",
                "salesVolume": "sales_volume",
                "name": "name",
            }
            if sort_by not in sort_mapping:
                return Response(
                    {"error": True, "message": "Query parameter 'sortBy' must be one of: price, createdDate, salesVolume, name."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            db_field = sort_mapping[sort_by]
            if sort_by == "salesVolume":
                queryset = queryset.order_by("-sales_volume")
            else:
                if sort_order == "desc":
                    queryset = queryset.order_by(f"-{db_field}")
                else:
                    queryset = queryset.order_by(db_field)
        else:
            queryset = queryset.order_by("-created_date")

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_queryset().get(pk=kwargs["pk"])
        except Product.DoesNotExist:
            return Response(
                {"error": True, "message": "Product not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(name='basedOn', description='Type: mainProduct or subProduct', required=True, type=str),
            OpenApiParameter(name='ids', description='Comma-separated category/subcategory IDs', required=True, type=str),
            OpenApiParameter(name='limit', description='Optional result limit', required=False, type=int),
        ]
    )
    @action(detail=False, methods=["get"], url_path="top-selling")
    def top_selling(self, request):
        based_on = request.query_params.get("basedOn", "").strip()
        ids_param = request.query_params.get("ids", "").strip()
        limit_param = request.query_params.get("limit")

        if based_on not in services.VALID_BASED_ON:
            return Response(
                {
                    "error": True,
                    "message": "Query parameter 'basedOn' is required and must be "
                    "'mainProduct' or 'subProduct'.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not ids_param:
            return Response(
                {"error": True, "message": "Query parameter 'ids' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        category_ids, invalid_ids = self._parse_ids(ids_param)
        if invalid_ids:
            return Response(
                {
                    "error": True,
                    "message": f"Invalid id values: {', '.join(invalid_ids)}",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not category_ids:
            return Response(
                {"error": True, "message": "At least one valid id must be provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        limit = self._parse_optional_limit(limit_param)
        if limit_param is not None and limit is None:
            return Response(
                {"error": True, "message": "Query parameter 'limit' must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        products = services.get_top_selling_products(
            based_on=based_on,
            category_ids=category_ids,
            limit=limit,
        )
        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(name='q', description='Search query', required=True, type=str),
            OpenApiParameter(name='priceRange', description='Price range in min|max format (e.g. 2.59|50.37)', required=False, type=str),
            OpenApiParameter(name='sortBy', description='Sort by: price, createdDate, salesVolume, name', required=False, type=str),
            OpenApiParameter(name='sortOrder', description='Sort order: asc, desc', required=False, type=str),
            OpenApiParameter(name='page', description='Required page number (starts at 1)', required=True, type=int),
        ]
    )
    @action(detail=False, methods=["get"], url_path="search-results")
    def search(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response(
                {"error": True, "message": "Search query parameter 'q' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        page_param = request.query_params.get("page")
        if not page_param:
            return Response(
                {"error": True, "message": "Query parameter 'page' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            page_num = int(page_param)
            if page_num < 1:
                raise ValueError()
        except ValueError:
            return Response(
                {"error": True, "message": "Query parameter 'page' must be a positive integer starting from 1."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = services.search_products(query)

        price_range = request.query_params.get("priceRange")
        if price_range:
            parts = price_range.split('|')
            if len(parts) == 2:
                min_str, max_str = parts[0].strip(), parts[1].strip()
                if min_str:
                    try:
                        queryset = queryset.filter(price__gte=Decimal(min_str))
                    except (ValueError, InvalidOperation):
                        return Response(
                            {"error": True, "message": "Invalid minimum price value."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                if max_str:
                    try:
                        queryset = queryset.filter(price__lte=Decimal(max_str))
                    except (ValueError, InvalidOperation):
                        return Response(
                            {"error": True, "message": "Invalid maximum price value."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
            else:
                return Response(
                    {"error": True, "message": "Query parameter 'priceRange' must be in 'min|max' format."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        sort_by = request.query_params.get("sortBy")
        sort_order = request.query_params.get("sortOrder", "asc")

        if sort_order not in ("asc", "desc"):
            return Response(
                {"error": True, "message": "Query parameter 'sortOrder' must be 'asc' or 'desc'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if sort_by:
            sort_mapping = {
                "price": "price",
                "createdDate": "created_date",
                "salesVolume": "sales_volume",
                "name": "name",
            }
            if sort_by not in sort_mapping:
                return Response(
                    {"error": True, "message": "Query parameter 'sortBy' must be one of: price, createdDate, salesVolume, name."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            db_field = sort_mapping[sort_by]
            if sort_by == "salesVolume":
                queryset = queryset.order_by("-sales_volume")
            else:
                if sort_order == "desc":
                    queryset = queryset.order_by(f"-{db_field}")
                else:
                    queryset = queryset.order_by(db_field)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def recommendations(self, request):
        product_ids_param = request.query_params.get("product_ids", "")
        product_ids = [
            pid.strip()
            for pid in product_ids_param.split(",")
            if self._is_valid_uuid(pid.strip())
        ] or None

        limit = self._parse_optional_limit(request.query_params.get("limit"), default=4)
        products = services.get_recommendations(product_ids=product_ids, limit=limit)

        if isinstance(products, dict):
            response_data = {
                category_id: ProductListSerializer(items, many=True).data
                for category_id, items in products.items()
            }
            return Response(response_data)

        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)

    @staticmethod
    def _is_valid_uuid(value):
        try:
            uuid.UUID(value)
            return True
        except (ValueError, AttributeError, TypeError):
            return False

    @classmethod
    def _parse_ids(cls, value):
        category_ids = []
        invalid_ids = []
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            if cls._is_valid_uuid(part):
                category_ids.append(part)
            else:
                invalid_ids.append(part)
        return category_ids, invalid_ids

    @staticmethod
    def _parse_optional_limit(value, default=None):
        if value is None or value == "":
            return default
        try:
            limit = int(value)
            if limit < 1:
                return None
            return limit
        except (TypeError, ValueError):
            return None


class SignupView(APIView):
    """Creates a new user account and returns a login link.

    No email is sent yet - the link is returned directly in the response.
    Once an email server is set up, this link will be emailed instead.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_signup"

    @extend_schema(
        tags=["Auth"],
        request=SignupSerializer,
        responses={201: LoginLinkResponseSerializer},
        description="Creates a new user account and returns a login link. "
        "No email is sent yet - the link is returned directly in the response.",
    )
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        token = auth_service.generate_magic_link_token(user)
        login_link = request.build_absolute_uri(f"/api/auth/verify/?token={token}")
        return Response(
            {
                "message": "Account created. An email will be sent with this link once "
                "email sending is set up. For now, use the link below to log in.",
                "loginLink": login_link,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Sends a login link for an existing user.

    No email is sent yet - the link is returned directly in the response.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    @extend_schema(
        tags=["Auth"],
        request=LoginSerializer,
        responses={200: LoginLinkResponseSerializer},
        description="Sends a login link for an existing user. "
        "No email is sent yet - the link is returned directly in the response.",
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {"error": True, "message": "No account found for this email. Please sign up first."},
                status=status.HTTP_404_NOT_FOUND,
            )

        token = auth_service.generate_magic_link_token(user)
        login_link = request.build_absolute_uri(f"/api/auth/verify/?token={token}")
        return Response(
            {
                "message": "An email will be sent with this link once email sending is "
                "set up. For now, use the link below to log in.",
                "loginLink": login_link,
            }
        )


class VerifyView(APIView):
    """Turns a login link's token into an auth token the client can use."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_verify"

    @extend_schema(
        tags=["Auth"],
        parameters=[
            OpenApiParameter(name="token", description="Token from the login link", required=True, type=str),
        ],
        responses={200: VerifyResponseSerializer},
        description="Turns the token from a login link into an auth token. "
        "Send the returned token as 'Authorization: Token <token>' on later requests.",
    )
    def get(self, request):
        serializer = VerifySerializer(data={"token": request.query_params.get("token")})
        serializer.is_valid(raise_exception=True)

        try:
            user_id = auth_service.verify_magic_link_token(serializer.validated_data["token"])
        except signing.SignatureExpired:
            return Response(
                {"error": True, "message": "This login link has expired. Please request a new one."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except signing.BadSignature:
            return Response(
                {"error": True, "message": "This login link is not valid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist:
            return Response(
                {"error": True, "message": "This account is not available."},
                status=status.HTTP_404_NOT_FOUND,
            )

        auth_token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": auth_token.key, "userId": str(user.id), "email": user.email})


class CheckoutView(APIView):
    """Creates an order for the logged in user, with order items for each product."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Checkout"],
        request=CheckoutSerializer,
        responses={201: OrderSerializer},
        description="Creates an order for the logged in user. Requires "
        "'Authorization: Token <token>' header from the verify API.",
    )
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = serializer.validated_data["user_id"]
        if user_id != request.user.id:
            return Response(
                {"error": True, "message": "You can only check out for your own account."},
                status=status.HTTP_403_FORBIDDEN,
            )

        items_data = serializer.validated_data["items"]
        product_ids = [item["product_id"] for item in items_data]
        products = Product.objects.active().in_bulk(product_ids)

        missing_ids = [str(pid) for pid in product_ids if pid not in products]
        if missing_ids:
            return Response(
                {"error": True, "message": f"Product(s) not found: {', '.join(missing_ids)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for item in items_data:
            product = products[item["product_id"]]
            if product.stock_count < item["quantity"]:
                return Response(
                    {
                        "error": True,
                        "message": f"Not enough stock for '{product.name}'. "
                        f"Available: {product.stock_count}, requested: {item['quantity']}.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        with transaction.atomic():
            order = Order.objects.create(user=request.user)
            for item in items_data:
                product = products[item["product_id"]]
                quantity = item["quantity"]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.price,
                )
                product.stock_count -= quantity
                product.sales_volume += quantity
                product.save(update_fields=["stock_count", "sales_volume"])

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
