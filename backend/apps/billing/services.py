import math

from django.conf import settings
from django.db import transaction
from django.db.models import Sum

from core.exceptions import InsufficientCredits

from .models import CreditLedger


def balance(user) -> int:
    return CreditLedger.objects.filter(user=user).aggregate(t=Sum("delta"))["t"] or 0


def minutes_for(duration_ms: int) -> int:
    return max(1, math.ceil(duration_ms / 60000))


def grant_signup_credits(user):
    if settings.SIGNUP_CREDIT_MINUTES > 0:
        CreditLedger.objects.create(user=user, delta=settings.SIGNUP_CREDIT_MINUTES, reason=CreditLedger.Reason.SIGNUP_GRANT)


def reserve(user, minutes: int, run):
    with transaction.atomic():
        type(user).objects.select_for_update().get(pk=user.pk)  # serialize concurrent reservations
        if balance(user) < minutes:
            raise InsufficientCredits(f"Insufficient credits: {minutes} min required, {balance(user)} available.")
        CreditLedger.objects.create(user=user, delta=-minutes, reason=CreditLedger.Reason.RUN_RESERVATION, run=run)


def refund(run):
    """Refund a run's reservation once (idempotent)."""
    user = run.project.owner
    reserved = CreditLedger.objects.filter(run=run, reason=CreditLedger.Reason.RUN_RESERVATION).aggregate(t=Sum("delta"))["t"] or 0
    refunded = CreditLedger.objects.filter(run=run, reason=CreditLedger.Reason.RUN_REFUND).aggregate(t=Sum("delta"))["t"] or 0
    due = -reserved - refunded
    if due > 0:
        CreditLedger.objects.create(user=user, delta=due, reason=CreditLedger.Reason.RUN_REFUND, run=run)
