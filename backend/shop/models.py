from django.db import models


class MainProductCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "main_product_category"
        verbose_name_plural = "main product categories"
        ordering = ["id"]

    def __str__(self):
        return self.name


class SubProductCategory(models.Model):
    name = models.CharField(max_length=100)
    main_category = models.ForeignKey(
        MainProductCategory,
        on_delete=models.CASCADE,
        related_name="subcategories",
        db_column="mainCategoryId",
    )

    class Meta:
        db_table = "sub_product_category"
        verbose_name_plural = "sub product categories"
        ordering = ["id"]
        unique_together = [("name", "main_category")]
        indexes = [
            models.Index(fields=["main_category"]),
        ]

    def __str__(self):
        return f"{self.main_category.name} - {self.name}"


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)


class Product(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    sub_category = models.ForeignKey(
        SubProductCategory,
        on_delete=models.PROTECT,
        related_name="products",
        db_column="subCategoryId",
    )
    image_url = models.URLField(max_length=500, db_column="imageUrl")
    stock_count = models.PositiveIntegerField(default=0, db_column="stockCount")
    sales_volume = models.PositiveIntegerField(default=0, db_column="salesVolume")
    is_deleted = models.BooleanField(default=False, db_column="isDeleted")
    created_date = models.DateTimeField(auto_now_add=True, db_column="createdDate")
    updated_date = models.DateTimeField(auto_now=True, db_column="updatedDate")

    objects = ProductQuerySet.as_manager()

    class Meta:
        db_table = "product"
        ordering = ["-created_date"]
        indexes = [
            models.Index(fields=["sub_category", "is_deleted"]),
            models.Index(fields=["is_deleted", "created_date"]),
            models.Index(fields=["name"]),
            models.Index(fields=["sales_volume"]),
        ]

    def __str__(self):
        return self.name

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=["is_deleted", "updated_date"])


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    created_date = models.DateTimeField(auto_now_add=True, db_column="createdDate")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED,
    )

    class Meta:
        db_table = "order"
        ordering = ["-created_date"]

    def __str__(self):
        return f"Order {self.pk}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        db_column="orderId",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
        db_column="productId",
    )
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "order_item"
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["order"]),
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"
