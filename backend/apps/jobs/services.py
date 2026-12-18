from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.billing import services as billing
from apps.media.models import MediaAsset
from apps.notifications.services import notify
from apps.projects.models import Project
from providers.registry import get_provider, provider_names

from .models import JobStage, PipelineRun
from .pipeline import STAGES

ACTIVE = (PipelineRun.Status.PENDING, PipelineRun.Status.RUNNING)


def validate_languages(project):
    langs = settings.SUPPORTED_LANGUAGES
    if project.target_lang not in langs or (project.source_lang != "auto" and project.source_lang not in langs):
        raise ValidationError("Unsupported language.")
    if project.source_lang == project.target_lang:
        raise ValidationError("Source and target languages must differ.")
    if not get_provider("tts").list_voices(project.target_lang):
        raise ValidationError(f"No TTS voice is available for '{project.target_lang}' with the configured provider.")


def dispatch(run, stage_name):
    from .tasks import run_stage

    spec = next(s for s in STAGES if s.name == stage_name)
    run_stage.apply_async(args=[str(run.id), stage_name], queue=spec.queue)


@transaction.atomic
def create_run(project: Project, render_options=None) -> PipelineRun:
    source = project.assets.filter(kind=MediaAsset.Kind.SOURCE_VIDEO).first()
    if not source:
        raise ValidationError("Upload a video before starting a run.")
    if project.runs.filter(status__in=ACTIVE).exists():
        raise ValidationError("A run is already in progress for this project.")
    if PipelineRun.objects.filter(project__owner=project.owner, status__in=ACTIVE).count() >= settings.MAX_CONCURRENT_RUNS_PER_USER:
        raise ValidationError("Too many concurrent runs; wait for one to finish.")
    validate_languages(project)
    run = PipelineRun.objects.create(
        project=project, status=PipelineRun.Status.PENDING,
        config={"providers": provider_names(), "render": render_options or {}},
    )
    run.credits_reserved = billing.minutes_for(source.duration_ms or 0)
    run.save(update_fields=["credits_reserved"])
    billing.reserve(project.owner, run.credits_reserved, run)
    JobStage.objects.bulk_create([JobStage(run=run, name=s.name, order=i) for i, s in enumerate(STAGES)])
    project.status = Project.Status.PROCESSING
    project.save(update_fields=["status", "updated_at"])
    transaction.on_commit(lambda: dispatch(run, STAGES[0].name))
    return run


@transaction.atomic
def retry_run(run: PipelineRun):
    if run.status != PipelineRun.Status.FAILED:
        raise ValidationError("Only failed runs can be retried.")
    if run.project.runs.filter(status__in=ACTIVE).exists():
        raise ValidationError("A run is already in progress for this project.")
    billing.reserve(run.project.owner, run.credits_reserved, run)
    pending = run.stages.exclude(status=JobStage.Status.SUCCEEDED).order_by("order")
    first = pending.first()
    pending.update(status=JobStage.Status.PENDING, progress=0, error="", transient_error=False)
    run.status, run.error, run.finished_at = PipelineRun.Status.PENDING, "", None
    run.save(update_fields=["status", "error", "finished_at", "updated_at"])
    run.project.status = Project.Status.PROCESSING
    run.project.save(update_fields=["status", "updated_at"])
    transaction.on_commit(lambda: dispatch(run, first.name))
    return run


def cancel_run(run: PipelineRun):
    if run.is_terminal:
        raise ValidationError("Run already finished.")
    run.status, run.finished_at = PipelineRun.Status.CANCELED, timezone.now()
    run.save(update_fields=["status", "finished_at", "updated_at"])
    run.project.status = Project.Status.DRAFT
    run.project.save(update_fields=["status", "updated_at"])
    billing.refund(run)
    notify(run.project.owner, "run.canceled", {"project": str(run.project_id), "run": str(run.id)})


def finish_success(run):
    run.status, run.finished_at = PipelineRun.Status.SUCCEEDED, timezone.now()
    run.save(update_fields=["status", "finished_at", "updated_at"])
    run.project.status = Project.Status.COMPLETED
    run.project.save(update_fields=["status", "updated_at"])
    notify(run.project.owner, "run.succeeded", {"project": str(run.project_id), "run": str(run.id)})


def finish_failure(run, stage_name, message):
    run.status, run.error, run.finished_at = PipelineRun.Status.FAILED, f"{stage_name}: {message}", timezone.now()
    run.save(update_fields=["status", "error", "finished_at", "updated_at"])
    run.project.status = Project.Status.FAILED
    run.project.save(update_fields=["status", "updated_at"])
    billing.refund(run)
    notify(run.project.owner, "run.failed", {"project": str(run.project_id), "run": str(run.id), "stage": stage_name, "error": message[:500]})
