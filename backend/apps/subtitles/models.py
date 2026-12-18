from django.db import models

from core.models import UUIDModel


def sub_path(instance, filename):
    return f"projects/{instance.project_id}/subtitles/{instance.id}-{filename}"


class SubtitleTrack(UUIDModel):
    class Format(models.TextChoices):
        SRT = "srt"
        VTT = "vtt"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="subtitle_tracks")
    run = models.ForeignKey("jobs.PipelineRun", on_delete=models.CASCADE, related_name="subtitle_tracks")
    language = models.CharField(max_length=5)
    format = models.CharField(max_length=3, choices=Format.choices)
    file = models.FileField(upload_to=sub_path, max_length=500)
