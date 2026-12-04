from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated
from rest_framework.response import Response
from rest_framework.views import exception_handler

from shop.authentication import TokenExpired


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None and isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        # Auth failures get an error code, so the frontend can tell
        # "log in again" (expired) apart from a missing or bad token.
        response.status_code = status.HTTP_401_UNAUTHORIZED
        response.data = {
            "error": _auth_error_code(exc),
            "message": _extract_message(response.data),
        }
    elif response is not None:
        response.data = {
            "error": True,
            "message": _extract_message(response.data),
            "details": response.data,
        }

    return response


def _auth_error_code(exc):
    if isinstance(exc, TokenExpired):
        return "token_expired"
    if isinstance(exc, NotAuthenticated):
        return "token_required"
    return "invalid_token"


def _extract_message(data):
    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])
        messages = []
        for key, value in data.items():
            if isinstance(value, list):
                messages.append(f"{key}: {', '.join(str(v) for v in value)}")
            else:
                messages.append(f"{key}: {value}")
        return "; ".join(messages)
    if isinstance(data, list):
        return "; ".join(str(item) for item in data)
    return str(data)
