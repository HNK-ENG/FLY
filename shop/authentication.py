from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class TokenExpired(AuthenticationFailed):
    default_detail = "This login has expired. Please log in again."
    default_code = "token_expired"


def is_token_expired(token) -> bool:
    expires_at = token.created + timedelta(days=settings.AUTH_TOKEN_EXPIRY_DAYS)
    return timezone.now() > expires_at


class ExpiringTokenAuthentication(TokenAuthentication):
    """Same as DRF's TokenAuthentication, but tokens expire after
    settings.AUTH_TOKEN_EXPIRY_DAYS days. An expired token is kept, so every
    request with it gets the 'token_expired' error. The verify API replaces
    it with a new one when the user logs in again."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)

        if is_token_expired(token):
            raise TokenExpired()

        return user, token
