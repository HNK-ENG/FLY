import json
import random
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from shop.models import MainProductCategory, Order, OrderItem, Product, SubProductCategory

MAIN_CATEGORIES = {
    "Damen": [
        "Frocks", "Tops & T-Shirts", "Jeans", "Denim", "Shorts", "Trousers",
        "Skirts", "Blouses", "Hoodies & Sweatshirts", "Jackets", "Dresses",
        "Underwear", "Sportswear", "Accessories",
    ],
    "Herren": [
        "T-Shirts", "Shirts", "Jeans", "Trousers", "Shorts",
        "Hoodies & Sweatshirts", "Jackets", "Suits", "Underwear",
        "Sportswear", "Polos", "Accessories",
    ],
    "Kinder": [
        "Girls' Dresses", "Girls' Tops", "Boys' T-Shirts", "Boys' Shirts",
        "Jeans", "Trousers", "Shorts", "Hoodies & Sweatshirts", "Jackets",
        "Sleepwear", "Sportswear",
    ],
    "Beauty": [
        "Skincare", "Makeup", "Haircare", "Fragrance", "Body Care",
        "Lip Care", "Accessories",
    ],
    "Home": [
        "Home Decor", "Kitchen", "Bedding", "Bathroom", "Storage",
        "Lighting", "Furniture", "Textiles",
    ],
}

DATA_DIR = Path(settings.BASE_DIR) / "data"

REQUIRED_PRODUCT_FIELDS = {
    "name", "description", "price", "sub_category",
    "stock_count", "sales_volume", "is_deleted", "image_url",
}


class Command(BaseCommand):
    help = "Seed database with categories, sample orders, and products loaded from backend/data/*.json."

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-orders",
            action="store_true",
            help="Skip generating sample orders and recomputing sales volume.",
        )

    def handle(self, *args, **options):
        skip_orders = options["skip_orders"]

        # Committed on its own, separate from product loading below: category
        # names/ids are stable across reruns (get_or_create matches by name),
        # so this is safe to run repeatedly and lets you look up real
        # SubProductCategory ids for the JSON files even if product loading
        # below then fails validation.
        self.stdout.write("Seeding categories...")
        self._seed_categories()

        self.stdout.write(f"Loading products from {DATA_DIR}...")
        with transaction.atomic():
            products = self._seed_products()

            if not skip_orders:
                self._seed_orders(products)

        self.stdout.write(self.style.SUCCESS("Seed data created successfully."))

    def _seed_categories(self):
        for main_name, sub_names in MAIN_CATEGORIES.items():
            main_category, _ = MainProductCategory.objects.get_or_create(name=main_name)
            for sub_name in sub_names:
                SubProductCategory.objects.get_or_create(
                    name=sub_name,
                    main_category=main_category,
                )

    def _seed_products(self):
        json_files = sorted(DATA_DIR.glob("*.json"))
        if not json_files:
            raise CommandError(f"No JSON files found in {DATA_DIR}")

        all_products = []
        for json_file in json_files:
            category = json_file.stem
            records = json.loads(json_file.read_text())
            self.stdout.write(f"  {category}: {len(records)} record(s)")

            for index, record in enumerate(records, start=1):
                product = self._load_product(category, index, record)
                all_products.append(product)

        return all_products

    def _load_product(self, category, index, record):
        missing = REQUIRED_PRODUCT_FIELDS - record.keys()
        if missing:
            raise CommandError(
                f"{category}.json record #{index} is missing field(s): {', '.join(sorted(missing))}"
            )

        try:
            sub_category = SubProductCategory.objects.get(pk=record["sub_category"])
        except (SubProductCategory.DoesNotExist, ValueError, ValidationError) as exc:
            raise CommandError(
                f"{category}.json record #{index} ('{record['name']}') has sub_category "
                f"'{record['sub_category']}', which doesn't match any SubProductCategory id. "
                "Look up the real id (e.g. via the admin, or "
                "'SubProductCategory.objects.filter(name=\"Jeans\", main_category__name=\"Damen\")' "
                "in 'manage.py shell') and update the JSON file."
            ) from exc

        product, _ = Product.objects.update_or_create(
            name=record["name"],
            sub_category=sub_category,
            defaults={
                "description": record["description"],
                "price": Decimal(str(record["price"])),
                "image_url": record.get("image_url") or "",
                "stock_count": record["stock_count"],
                "sales_volume": record["sales_volume"],
                "is_deleted": record["is_deleted"],
            },
        )

        # created_date/updated_date are auto_now_add/auto_now, so save() above
        # always overwrote them with now() - apply the JSON's values via a
        # queryset update, which bypasses that auto-now handling.
        timestamps = {}
        if record.get("created_date"):
            created_date = parse_datetime(record["created_date"])
            if created_date:
                timestamps["created_date"] = created_date
        if record.get("updated_date"):
            updated_date = parse_datetime(record["updated_date"])
            if updated_date:
                timestamps["updated_date"] = updated_date
        if timestamps:
            Product.objects.filter(pk=product.pk).update(**timestamps)

        return product

    def _seed_orders(self, products):
        if not products:
            return

        self.stdout.write("Creating sample orders for sales data...")
        OrderItem.objects.all().delete()
        Order.objects.all().delete()

        sample_products = random.sample(products, min(len(products), 500))
        for _ in range(200):
            order = Order.objects.create(status=Order.Status.COMPLETED)
            order_products = random.sample(sample_products, k=random.randint(1, min(4, len(sample_products))))
            for product in order_products:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=random.randint(1, 5),
                    price=product.price,
                )

        self.stdout.write("Updating product sales volumes...")
        from django.db.models import OuterRef, Subquery, Sum
        from django.db.models.functions import Coalesce

        sales_subquery = OrderItem.objects.filter(
            product_id=OuterRef('pk'),
            order__status=Order.Status.COMPLETED
        ).values('product_id').annotate(
            total=Sum('quantity')
        ).values('total')

        Product.objects.all().update(
            sales_volume=Coalesce(Subquery(sales_subquery), 0)
        )
