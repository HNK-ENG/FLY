# Generated manually for initial schema (UUID primary keys)

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="MainProductCategory",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100, unique=True)),
            ],
            options={
                "verbose_name_plural": "main product categories",
                "db_table": "main_product_category",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Order",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_date", models.DateTimeField(auto_now_add=True, db_column="createdDate")),
                ("status", models.CharField(
                    choices=[("pending", "Pending"), ("completed", "Completed"), ("cancelled", "Cancelled")],
                    default="completed",
                    max_length=20,
                )),
            ],
            options={
                "db_table": "order",
                "ordering": ["-created_date"],
            },
        ),
        migrations.CreateModel(
            name="SubProductCategory",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100)),
                ("main_category", models.ForeignKey(
                    db_column="mainCategoryId",
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="subcategories",
                    to="shop.mainproductcategory",
                )),
            ],
            options={
                "verbose_name_plural": "sub product categories",
                "db_table": "sub_product_category",
                "ordering": ["name"],
                "unique_together": {("name", "main_category")},
            },
        ),
        migrations.CreateModel(
            name="Product",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=255)),
                ("description", models.TextField()),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("image_url", models.URLField(db_column="imageUrl", max_length=500)),
                ("stock_count", models.PositiveIntegerField(db_column="stockCount", default=0)),
                ("sales_volume", models.PositiveIntegerField(db_column="salesVolume", default=0)),
                ("is_deleted", models.BooleanField(db_column="isDeleted", default=False)),
                ("created_date", models.DateTimeField(auto_now_add=True, db_column="createdDate")),
                ("updated_date", models.DateTimeField(auto_now=True, db_column="updatedDate")),
                ("sub_category", models.ForeignKey(
                    db_column="subCategoryId",
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="products",
                    to="shop.subproductcategory",
                )),
            ],
            options={
                "db_table": "product",
                "ordering": ["-created_date"],
            },
        ),
        migrations.CreateModel(
            name="OrderItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("quantity", models.PositiveIntegerField()),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("order", models.ForeignKey(
                    db_column="orderId",
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="items",
                    to="shop.order",
                )),
                ("product", models.ForeignKey(
                    db_column="productId",
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="order_items",
                    to="shop.product",
                )),
            ],
            options={
                "db_table": "order_item",
            },
        ),
        migrations.AddIndex(
            model_name="subproductcategory",
            index=models.Index(fields=["main_category"], name="subcat_main_category_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["sub_category", "is_deleted"], name="product_subcat_del_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["is_deleted", "created_date"], name="product_del_created_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["name"], name="product_name_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["sales_volume"], name="product_sales_volume_idx"),
        ),
        migrations.AddIndex(
            model_name="orderitem",
            index=models.Index(fields=["product"], name="order_item_product_idx"),
        ),
        migrations.AddIndex(
            model_name="orderitem",
            index=models.Index(fields=["order"], name="order_item_order_idx"),
        ),
    ]
