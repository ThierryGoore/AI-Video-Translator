from django.db import models

from core.models import UUIDModel


def dub_path(instance, filename):
    return f"projects/{instance.translated.segment.project_id}/dubbing/{instance.id}-{filename}"


class DubbedSegment(UUIDModel):
    translated = models.OneToOneField("translation.TranslatedSegment", on_delete=models.CASCADE, related_name="dub")
    raw_audio = models.FileField(upload_to=dub_path, max_length=500)
    raw_duration_ms = models.PositiveIntegerField()
    synced_audio = models.FileField(upload_to=dub_path, max_length=500, blank=True)
    tempo = models.FloatField(default=1.0)
    final_duration_ms = models.PositiveIntegerField(null=True, blank=True)
    start_ms = models.PositiveIntegerField(null=True, blank=True)
    overflow = models.BooleanField(default=False)  # still longer than its window after sync
