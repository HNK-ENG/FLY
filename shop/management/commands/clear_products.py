from django.core.management.base import BaseCommand, CommandError
from django.db.models import ProtectedError

from shop.models import Product


class Command(BaseCommand):
    help = "Delete all products."

    def add_arguments(self, parser):
        parser.add_argument(
            "--noinput", "--no-input",
            action="store_false", dest="interactive",
            help="Do not prompt for confirmation before deleting.",
        )

    def handle(self, *args, **options):
        count = Product.objects.count()
        if count == 0:
            self.stdout.write("No products to delete.")
            return

        if options["interactive"]:
            confirm = input(f"This will permanently delete {count} product(s). Type 'yes' to continue: ")
            if confirm != "yes":
                self.stdout.write("Cancelled.")
                return

        try:
            Product.objects.all().delete()
        except ProtectedError as exc:
            raise CommandError(
                "Cannot delete products: some products still have order items "
                "attached. Run 'manage.py clear_orders' first."
            ) from exc

        self.stdout.write(self.style.SUCCESS("Products deleted successfully."))
