import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from shop.models import Product, SubProductCategory

DATA_DIR = Path(settings.BASE_DIR) / "data"

REQUIRED_PRODUCT_FIELDS = {
    "name", "description", "price", "sub_category",
    "stock_count", "sales_volume", "is_deleted", "image_url",
}


class Command(BaseCommand):
    help = "Load products from data/*.json into the product table."
    data_dir = DATA_DIR

    def handle(self, *args, **options):
        self.stdout.write(f"Loading products from {self.data_dir}...")
        with transaction.atomic():
            products = self._seed_products()
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(products)} product(s) successfully."))

    def _seed_products(self):
        json_files = sorted(self.data_dir.glob("*.json"))
        if not json_files:
            raise CommandError(f"No JSON files found in {self.data_dir}")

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
