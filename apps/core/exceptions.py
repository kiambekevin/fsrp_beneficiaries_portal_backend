from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        logger.exception(f"Unhandled: {exc}")
        return Response(
            {"error": "Internal server error", "code": "SERVER_ERROR"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    # Strip internal stack traces if DEBUG is False
    response.data = {
        "error": response.data.get('detail', 'An error occurred'),
        "code": exc.__class__.__name__
    }
    return response