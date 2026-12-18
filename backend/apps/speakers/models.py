from django.db import models

from core.models import UUIDModel


class Speaker(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="speakers")
    label = models.CharField(max_length=50)  # SPEAKER_00 ...
    name = models.CharField(max_length=100, blank=True)
    voice = models.ForeignKey("voices.VoiceProfile", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["label"]
        constraints = [models.UniqueConstraint(fields=["project", "label"], name="uniq_speaker_label_per_project")]
