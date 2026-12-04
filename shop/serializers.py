from rest_framework import serializers

from shop.models import CartItem, MainProductCategory, Order, OrderItem, Product, SubProductCategory, User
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


class SignupSerializer(serializers.ModelSerializer):
    returnTo = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = (
            "email",
            "phone_number",
            "recovery_phone_number",
            "street_name",
            "house_number",
            "postal_code",
            "country",
            "returnTo",
        )

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists. Please log in instead."
            )
        return value

    def create(self, validated_data):
        validated_data.pop("returnTo", None)
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    returnTo = serializers.CharField()


class VerifySerializer(serializers.Serializer):
    token = serializers.CharField()


class LoginLinkResponseSerializer(serializers.Serializer):
    loginUrl = serializers.CharField()


class VerifyResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    userId = serializers.CharField()
    email = serializers.EmailField()


class UserDetailSerializer(serializers.ModelSerializer):
    """The account details of a user, for the frontend's account page.

    The password and the permission flags are deliberately left out.
    """

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "phone_number",
            "recovery_phone_number",
            "street_name",
            "house_number",
            "postal_code",
            "country",
            "date_joined",
        )

    def to_representation(self, instance):
        return camelize(super().to_representation(instance))


class CheckoutItemSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    items = CheckoutItemSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        return value


class CartItemSerializer(serializers.ModelSerializer):
    productId = serializers.UUIDField(source="product_id", read_only=True)

    class Meta:
        model = CartItem
        fields = ("productId", "quantity")


class CartItemAddSerializer(serializers.Serializer):
    productId = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class CartItemUpdateSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)


class CartMergeSerializer(serializers.Serializer):
    items = CartItemAddSerializer(many=True)


class FavoriteMergeSerializer(serializers.Serializer):
    productIds = serializers.ListField(child=serializers.UUIDField())


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ("id", "product", "quantity", "price")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ("id", "user", "status", "created_date", "items")

    def to_representation(self, instance):
        return camelize(super().to_representation(instance))


class OrderDetailProductSerializer(serializers.ModelSerializer):
    product_id = serializers.UUIDField(source="product.id")
    name = serializers.CharField(source="product.name")
    image_url = serializers.URLField(source="product.image_url")

    class Meta:
        model = OrderItem
        fields = ("product_id", "name", "image_url", "price", "quantity")


class OrderDetailSerializer(serializers.ModelSerializer):
    order_id = serializers.UUIDField(source="id")
    products = OrderDetailProductSerializer(source="items", many=True)

    class Meta:
        model = Order
        fields = ("order_id", "status", "created_date", "products")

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
