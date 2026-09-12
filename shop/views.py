import uuid
from decimal import Decimal, InvalidOperation
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from shop.models import MainProductCategory, Product, SubProductCategory
from shop.pagination import ProductPagination, StandardResultsSetPagination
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
