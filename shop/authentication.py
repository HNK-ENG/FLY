from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ExpiringTokenAuthentication(TokenAuthentication):
    """Same as DRF's TokenAuthentication, but tokens expire after
    settings.AUTH_TOKEN_EXPIRY_DAYS days. An expired token is deleted,
    so the user must log in again to get a new one."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)

        expiry_days = settings.AUTH_TOKEN_EXPIRY_DAYS
        expires_at = token.created + timedelta(days=expiry_days)
        if timezone.now() > expires_at:
            token.delete()
            raise AuthenticationFailed("This login has expired. Please log in again.")

        return user, token
