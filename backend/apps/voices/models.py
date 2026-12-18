from django.db import models

from core.models import UUIDModel


class VoiceProfile(UUIDModel):
    provider = models.CharField(max_length=200)
    voice_id = models.CharField(max_length=200)
    language = models.CharField(max_length=5)
    gender = models.CharField(max_length=10, blank=True)
    label = models.CharField(max_length=200)

    class Meta:
        ordering = ["provider", "language", "voice_id"]
        constraints = [models.UniqueConstraint(fields=["provider", "voice_id", "language"], name="uniq_voice")]
