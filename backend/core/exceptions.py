from rest_framework.response import Response
from rest_framework.views import exception_handler


class PipelineError(Exception):
    """Base error for pipeline stages. `transient` errors are retried."""

    transient = False


class TransientError(PipelineError):
    transient = True


class PermanentError(PipelineError):
    transient = False


class InsufficientCredits(Exception):
    pass


def api_exception_handler(exc, context):
    if isinstance(exc, InsufficientCredits):
        return Response({"detail": str(exc) or "Insufficient credits."}, status=402)
    return exception_handler(exc, context)
