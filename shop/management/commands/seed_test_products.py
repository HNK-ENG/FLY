from shop.management.commands.seed_products import Command as SeedProductsCommand
from shop.management.test_seed import TEST_DATA_DIR, require_test_seed


class Command(SeedProductsCommand):
    help = (
        "Load the e2e test products from data/test/products/*.json. "
        "Only runs when ALLOW_TEST_SEED=true."
    )
    data_dir = TEST_DATA_DIR / "products"

    def handle(self, *args, **options):
        require_test_seed()
        super().handle(*args, **options)
