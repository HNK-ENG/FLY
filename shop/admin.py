from django.contrib import admin

from shop.models import CartItem, Favorite, MainProductCategory, Order, OrderItem, Product, SubProductCategory, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "phone_number", "recovery_phone_number", "is_active", "is_staff", "date_joined")
    search_fields = ("email", "phone_number", "recovery_phone_number")
    exclude = ("password",)


@admin.register(MainProductCategory)
class MainProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(SubProductCategory)
class SubProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "main_category")
    list_filter = ("main_category",)
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "sub_category", "stock_count", "is_deleted")
    list_filter = ("is_deleted", "sub_category__main_category")
    search_fields = ("name", "description")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_date")
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "product", "quantity", "price")
    list_filter = ("product",)
    search_fields = ("order__id", "product__name")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "created_date")
    search_fields = ("user__email", "product__name")


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "quantity", "created_date")
    search_fields = ("user__email", "product__name")
