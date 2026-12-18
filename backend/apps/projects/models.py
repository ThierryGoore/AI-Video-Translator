from django.conf import settings
from django.db import models

from core.models import UUIDModel


class Project(UUIDModel):
    class Status(models.TextChoices):
        DRAFT = "draft"
        PROCESSING = "processing"
        COMPLETED = "completed"
        FAILED = "failed"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=200)
    source_lang = models.CharField(max_length=5, default="auto")  # "auto" = detect
    target_lang = models.CharField(max_length=5)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
