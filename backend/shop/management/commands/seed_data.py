import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from shop.models import MainProductCategory, Order, OrderItem, Product, SubProductCategory
from shop.storage import generate_placeholder_image, upload_image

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

ADJECTIVES = [
    "Classic", "Premium", "Essential", "Modern", "Vintage", "Comfort",
    "Elegant", "Casual", "Sport", "Urban", "Soft", "Lightweight",
]

PRODUCTS_PER_SUBCATEGORY = 50


class Command(BaseCommand):
    help = "Seed database with categories, products, images, and sample orders."

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-images",
            action="store_true",
            help="Skip uploading images to MinIO (uses placeholder URLs).",
        )
        parser.add_argument(
            "--products-per-subcategory",
            type=int,
            default=PRODUCTS_PER_SUBCATEGORY,
            help="Number of products to create per subcategory.",
        )

    def handle(self, *args, **options):
        skip_images = options["skip_images"]
        products_per_sub = options["products_per_subcategory"]

        self.stdout.write("Seeding categories and products...")
        with transaction.atomic():
            self._seed_categories()
            products = self._seed_products(products_per_sub, skip_images)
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

    def _seed_products(self, products_per_sub, skip_images):
        all_products = []
        subcategories = SubProductCategory.objects.select_related("main_category").all()

        for subcategory in subcategories:
            self.stdout.write(f"  Creating products for {subcategory}...")
            for index in range(1, products_per_sub + 1):
                adjective = random.choice(ADJECTIVES)
                name = f"{adjective} {subcategory.name} {index:03d}"
                description = (
                    f"A {adjective.lower()} {subcategory.name.lower()} from our "
                    f"{subcategory.main_category.name} collection. Designed for everyday "
                    "comfort and style."
                )
                price = Decimal(str(round(random.uniform(9.99, 199.99), 2)))
                stock_count = random.randint(5, 150)
                object_key = (
                    f"{subcategory.main_category.name.lower()}/"
                    f"{subcategory.name.lower().replace(' ', '-').replace(chr(39), '')}/"
                    f"product-{index:03d}.jpg"
                )

                if skip_images:
                    from django.conf import settings
                    image_url = (
                        f"{settings.MINIO_PUBLIC_URL.rstrip('/')}/"
                        f"{settings.MINIO_BUCKET}/{object_key}"
                    )
                else:
                    color = (
                        random.randint(160, 230),
                        random.randint(160, 230),
                        random.randint(160, 230),
                    )
                    image_bytes = generate_placeholder_image(label=name)
                    try:
                        image_url = upload_image(object_key, image_bytes)
                    except Exception as exc:
                        self.stdout.write(
                            self.style.WARNING(
                                f"    MinIO upload failed for {object_key}: {exc}. Using URL placeholder."
                            )
                        )
                        from django.conf import settings
                        image_url = (
                            f"{settings.MINIO_PUBLIC_URL.rstrip('/')}/"
                            f"{settings.MINIO_BUCKET}/{object_key}"
                        )

                product, _ = Product.objects.update_or_create(
                    name=name,
                    sub_category=subcategory,
                    defaults={
                        "description": description,
                        "price": price,
                        "image_url": image_url,
                        "stock_count": stock_count,
                        "is_deleted": False,
                    },
                )
                all_products.append(product)

        return all_products

    def _seed_orders(self, products):
        self.stdout.write("Creating sample orders for sales data...")
        OrderItem.objects.all().delete()
        Order.objects.all().delete()

        sample_products = random.sample(products, min(len(products), 500))
        for _ in range(200):
            order = Order.objects.create(status=Order.Status.COMPLETED)
            order_products = random.sample(sample_products, k=random.randint(1, 4))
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
