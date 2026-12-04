from django.db.models import Q, Sum
from django.db.models.functions import Coalesce

from shop.models import MainProductCategory, Product


LANDING_MAIN_CATEGORY_NAMES = ("Damen", "Herren", "Kinder")

BASED_ON_MAIN_PRODUCT = "mainProduct"
BASED_ON_SUB_PRODUCT = "subProduct"
VALID_BASED_ON = {BASED_ON_MAIN_PRODUCT, BASED_ON_SUB_PRODUCT}


def _top_selling_queryset():
    return (
        Product.objects.active()
        .select_related("sub_category__main_category")
        .order_by("-sales_volume", "name")
    )


def get_top_selling_products(based_on: str, category_ids: list[str], limit: int | None = None):
    queryset = _top_selling_queryset()

    if based_on == BASED_ON_MAIN_PRODUCT:
        queryset = queryset.filter(sub_category__main_category_id__in=category_ids)
    else:
        queryset = queryset.filter(sub_category_id__in=category_ids)

    if limit is not None:
        queryset = queryset[:limit]

    return list(queryset)


def get_recommendations(product_ids: list[str] | None = None, limit: int | None = 4):
    if not product_ids:
        landing_ids = list(
            MainProductCategory.objects.filter(name__in=LANDING_MAIN_CATEGORY_NAMES)
            .order_by("id")
            .values_list("id", flat=True)
        )
        return get_top_selling_products(BASED_ON_MAIN_PRODUCT, landing_ids, limit=limit)

    subcategory_ids = list(
        Product.objects.active()
        .filter(pk__in=product_ids)
        .values_list("sub_category_id", flat=True)
        .distinct()
    )

    if not subcategory_ids:
        landing_ids = list(
            MainProductCategory.objects.filter(name__in=LANDING_MAIN_CATEGORY_NAMES)
            .order_by("id")
            .values_list("id", flat=True)
        )
        return get_top_selling_products(BASED_ON_MAIN_PRODUCT, landing_ids, limit=limit)

    queryset = _top_selling_queryset().filter(sub_category_id__in=subcategory_ids).exclude(
        pk__in=product_ids
    )
    if limit is not None:
        queryset = queryset[:limit]
    return list(queryset)


def search_filter(query: str):
    return (
        Q(name__icontains=query)
        | Q(description__icontains=query)
        | Q(sub_category__name__icontains=query)
        | Q(sub_category__main_category__name__icontains=query)
    )


def search_products(query: str):
    return (
        Product.objects.active()
        .filter(search_filter(query))
        .select_related("sub_category__main_category")
        .distinct()
        .order_by("name")
    )
