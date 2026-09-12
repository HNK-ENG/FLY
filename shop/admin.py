from django.contrib import admin

from shop.models import MainProductCategory, Order, OrderItem, Product, SubProductCategory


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
    list_display = ("id", "status", "created_date")
    inlines = [OrderItemInline]
