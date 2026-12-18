from django.db import models

from core.models import UUIDModel


class TranslatedSegment(UUIDModel):
    segment = models.OneToOneField("transcription.TranscriptSegment", on_delete=models.CASCADE, related_name="translation")
    text = models.TextField()
    provider = models.CharField(max_length=100)
    version = models.PositiveIntegerField(default=1)
