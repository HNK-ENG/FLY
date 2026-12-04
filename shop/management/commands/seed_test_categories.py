import json

from shop.management.commands.seed_categories import Command as SeedCategoriesCommand
from shop.management.test_seed import TEST_DATA_DIR, require_test_seed


class Command(SeedCategoriesCommand):
    help = (
        "Seed the e2e test categories from data/test/categories.json. "
        "Only runs when ALLOW_TEST_SEED=true."
    )

    def get_categories(self):
        return json.loads((TEST_DATA_DIR / "categories.json").read_text())

    def handle(self, *args, **options):
        require_test_seed()
        super().handle(*args, **options)
