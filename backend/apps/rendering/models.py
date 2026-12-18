from django.db import models

from core.models import UUIDModel


def out_path(instance, filename):
    return f"projects/{instance.project_id}/output/{instance.id}-{filename}"


class RenderOutput(UUIDModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="outputs")
    run = models.ForeignKey("jobs.PipelineRun", on_delete=models.CASCADE, related_name="outputs")
    file = models.FileField(upload_to=out_path, max_length=500)
    size_bytes = models.BigIntegerField(default=0)
    duration_ms = models.IntegerField(null=True, blank=True)
    options = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]
