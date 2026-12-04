import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

# Fixed namespace for deriving deterministic category ids via uuid5, so the
# same category name always gets the same id on every environment (local,
# CI, prod) instead of a fresh random uuid4 each time a DB is (re)seeded.
# This must never change - changing it would change every category id.
CATEGORY_NAMESPACE = uuid.UUID("4dd9ada2-2433-43a5-9609-e4e566f9e8f8")


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, db_column="phoneNumber")
    recovery_phone_number = models.CharField(max_length=20, blank=True, db_column="recoveryPhoneNumber")
    street_name = models.CharField(max_length=255, db_column="streetName")
    house_number = models.CharField(max_length=20, db_column="houseNumber")
    postal_code = models.CharField(max_length=20, db_column="postalCode")
    country = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True, db_column="isActive")
    is_staff = models.BooleanField(default=False, db_column="isStaff")
    date_joined = models.DateTimeField(auto_now_add=True, db_column="dateJoined")

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "user"

    def __str__(self):
        return self.email


class MainProductCategory(models.Model):
    id = models.UUIDField(primary_key=True, editable=False)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "main_product_category"
        verbose_name_plural = "main product categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = uuid.uuid5(CATEGORY_NAMESPACE, self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class SubProductCategory(models.Model):
    id = models.UUIDField(primary_key=True, editable=False)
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
        ordering = ["name"]
        unique_together = [("name", "main_category")]
        indexes = [
            models.Index(fields=["main_category"], name="subcat_main_category_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = uuid.uuid5(CATEGORY_NAMESPACE, f"{self.main_category.name}:{self.name}")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.main_category.name} - {self.name}"


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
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
            models.Index(fields=["sub_category", "is_deleted"], name="product_subcat_del_idx"),
            models.Index(fields=["is_deleted", "created_date"], name="product_del_created_idx"),
            models.Index(fields=["name"], name="product_name_idx"),
            models.Index(fields=["sales_volume"], name="product_sales_volume_idx"),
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="orders",
        db_column="userId",
        null=True,
        blank=True,
    )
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
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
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
            models.Index(fields=["product"], name="order_item_product_idx"),
            models.Index(fields=["order"], name="order_item_order_idx"),
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"


class Favorite(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="favorites",
        db_column="userId",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="favorites",
        db_column="productId",
    )
    created_date = models.DateTimeField(auto_now_add=True, db_column="createdDate")

    class Meta:
        db_table = "favorite"
        ordering = ["-created_date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="favorite_user_product_uniq"),
        ]

    def __str__(self):
        return f"{self.user} - {self.product}"


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="cart_items",
        db_column="userId",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
        db_column="productId",
    )
    quantity = models.PositiveIntegerField()
    created_date = models.DateTimeField(auto_now_add=True, db_column="createdDate")

    class Meta:
        db_table = "cart_item"
        ordering = ["created_date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="cart_item_user_product_uniq"),
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product} ({self.user})"
