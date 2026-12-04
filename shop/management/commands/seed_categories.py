from django.core.management.base import BaseCommand

from shop.models import MainProductCategory, SubProductCategory

MAIN_CATEGORIES = {
    "Damen": [
        "Dresses", "Jackets", "Tops & T-Shirts", "Jeans", "Denim", "Shorts", "Trousers",
        "Skirts", "Blouses", "Hoodies & Sweatshirts",  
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


class Command(BaseCommand):
    help = "Seed the database with main categories and subcategories."

    def get_categories(self):
        return MAIN_CATEGORIES

    def handle(self, *args, **options):
        self.stdout.write("Seeding categories...")
        for main_name, sub_names in self.get_categories().items():
            main_category, _ = MainProductCategory.objects.get_or_create(name=main_name)
            for sub_name in sub_names:
                SubProductCategory.objects.get_or_create(
                    name=sub_name,
                    main_category=main_category,
                )
        self.stdout.write(self.style.SUCCESS("Categories seeded successfully."))
