from urllib.parse import urlencode

from django.conf import settings
from django.core import signing

# Login links expire after this many seconds (15 minutes).
MAGIC_LINK_MAX_AGE = 60 * 15
MAGIC_LINK_SALT = "shop.magic-login"


def generate_magic_link_token(user) -> str:
    return signing.dumps({"user_id": str(user.id)}, salt=MAGIC_LINK_SALT)


def build_magic_link_url(token: str, return_to: str) -> str:
    """Builds the login link the user opens to sign in."""
    query = urlencode({"token": token, "returnTo": return_to})
    return f"{settings.FRONTEND_BASE_URL}/30724/login/verify?{query}"


def verify_magic_link_token(token: str) -> str:
    """Returns the user id stored in the token.

    Raises signing.SignatureExpired if the link is too old, or
    signing.BadSignature if the token was changed or is not valid.
    """
    data = signing.loads(token, salt=MAGIC_LINK_SALT, max_age=MAGIC_LINK_MAX_AGE)
    return data["user_id"]
