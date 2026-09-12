from rest_framework import serializers

from shop.models import MainProductCategory, Product, SubProductCategory
from shop.utils import camelize


class SubProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubProductCategory
        fields = ("id", "name")


class MainProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MainProductCategory
        fields = ("id", "name")


class ProductListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("id", "name", "image_url", "price")

    def to_representation(self, instance):
        return camelize(super().to_representation(instance))


class ProductDetailSerializer(serializers.ModelSerializer):
    subcategory = SubProductCategorySerializer(source="sub_category", read_only=True)
    main_category = MainProductCategorySerializer(
        source="sub_category.main_category", read_only=True
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "description",
            "price",
            "subcategory",
            "main_category",
            "image_url",
            "stock_count",
            "created_date",
            "updated_date",
        )

    def to_representation(self, instance):
        return camelize(super().to_representation(instance))
