import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import CommandError

TEST_DATA_DIR = Path(settings.BASE_DIR) / "data" / "test"


def require_test_seed():
    if os.environ.get("ALLOW_TEST_SEED", "").lower() != "true":
        raise CommandError(
            "Refusing to seed test data: ALLOW_TEST_SEED is not 'true'. "
            "This command is meant for the e2e test stack (docker-compose.test.yml) only."
        )
