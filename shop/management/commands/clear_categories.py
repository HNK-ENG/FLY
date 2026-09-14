from django.core.management.base import BaseCommand, CommandError
from django.db.models import ProtectedError

from shop.models import MainProductCategory


class Command(BaseCommand):
    help = "Delete all main categories and subcategories."

    def add_arguments(self, parser):
        parser.add_argument(
            "--noinput", "--no-input",
            action="store_false", dest="interactive",
            help="Do not prompt for confirmation before deleting.",
        )

    def handle(self, *args, **options):
        count = MainProductCategory.objects.count()
        if count == 0:
            self.stdout.write("No categories to delete.")
            return

        if options["interactive"]:
            confirm = input(
                f"This will permanently delete {count} main categor(y/ies) and all "
                "their subcategories. Type 'yes' to continue: "
            )
            if confirm != "yes":
                self.stdout.write("Cancelled.")
                return

        try:
            MainProductCategory.objects.all().delete()
        except ProtectedError as exc:
            raise CommandError(
                "Cannot delete categories: some subcategories still have products "
                "attached. Run 'manage.py clear_products' first."
            ) from exc

        self.stdout.write(self.style.SUCCESS("Categories deleted successfully."))
