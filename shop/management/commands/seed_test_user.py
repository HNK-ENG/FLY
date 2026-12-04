from django.core.management.base import BaseCommand

from shop.management.test_seed import require_test_seed
from shop.models import User

E2E_USER_EMAIL = "e2e-user@example.com"

E2E_USER_FIELDS = {
    "phone_number": "+31600000001",
    "recovery_phone_number": "+31600000002",
    "street_name": "Teststraat",
    "house_number": "1",
    "postal_code": "1011AB",
    "country": "NL",
}


class Command(BaseCommand):
    help = (
        f"Create the e2e test user ({E2E_USER_EMAIL}). "
        "Only runs when ALLOW_TEST_SEED=true, as set by docker-compose.test.yml."
    )

    def handle(self, *args, **options):
        require_test_seed()

        user = User.objects.filter(email=E2E_USER_EMAIL).first()
        if user is None:
            User.objects.create_user(email=E2E_USER_EMAIL, **E2E_USER_FIELDS)
            self.stdout.write(self.style.SUCCESS(f"Created test user {E2E_USER_EMAIL}."))
            return

        for field, value in E2E_USER_FIELDS.items():
            setattr(user, field, value)
        user.is_active = True
        user.save()
        self.stdout.write(self.style.SUCCESS(f"Test user {E2E_USER_EMAIL} already exists; reset its details."))
