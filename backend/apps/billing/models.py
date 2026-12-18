from django.conf import settings
from django.db import models

from core.models import UUIDModel


class CreditLedger(UUIDModel):
    """Append-only ledger; the balance is the sum of deltas (in minutes of video)."""

    class Reason(models.TextChoices):
        SIGNUP_GRANT = "signup_grant"
        RUN_RESERVATION = "run_reservation"
        RUN_REFUND = "run_refund"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ledger")
    delta = models.IntegerField()
    reason = models.CharField(max_length=20, choices=Reason.choices)
    run = models.ForeignKey("jobs.PipelineRun", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("Ledger entries are immutable")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Ledger entries are immutable")
