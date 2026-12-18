from django.db import models

from core.models import UUIDModel


class TranscriptSegment(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="segments")
    speaker = models.ForeignKey("speakers.Speaker", null=True, blank=True, on_delete=models.SET_NULL, related_name="segments")
    index = models.PositiveIntegerField()
    start_ms = models.PositiveIntegerField()
    end_ms = models.PositiveIntegerField()
    text = models.TextField()
    confidence = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["project", "start_ms", "index"]
        indexes = [models.Index(fields=["project", "start_ms"])]

    @property
    def duration_ms(self):
        return self.end_ms - self.start_ms
