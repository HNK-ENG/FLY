from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from shop.models import MainProductCategory, Product, SubProductCategory
from shop.pagination import StandardResultsSetPagination
from shop.serializers import (
    MainProductCategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    SubProductCategorySerializer,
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
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        subcategory_id = self.request.query_params.get("subcategory")
        if subcategory_id:
            queryset = queryset.filter(sub_category_id=subcategory_id)
        return queryset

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

        grouped = services.get_top_selling_products(
            based_on=based_on,
            category_ids=category_ids,
            limit=limit,
        )
        response_data = {
            category_id: ProductListSerializer(products, many=True).data
            for category_id, products in grouped.items()
        }
        return Response(response_data)

    @action(detail=False, methods=["get"])
    def search(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response(
                {"error": True, "message": "Search query parameter 'q' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = services.search_products(query)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ProductListSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def recommendations(self, request):
        product_ids_param = request.query_params.get("product_ids", "")
        product_ids = [
            int(pid.strip())
            for pid in product_ids_param.split(",")
            if pid.strip().isdigit()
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
    def _parse_ids(value):
        category_ids = []
        invalid_ids = []
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            if part.isdigit():
                category_ids.append(int(part))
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
