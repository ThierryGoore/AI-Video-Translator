import logging
import time

from celery import shared_task
from django.utils import timezone

from core.exceptions import PipelineError

from . import services
from .context import StageContext
from .models import JobStage, PipelineRun
from .pipeline import STAGE_BY_NAME, STAGES

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 4


@shared_task(bind=True, max_retries=MAX_ATTEMPTS)
def run_stage(self, run_id, stage_name):
    run = PipelineRun.objects.select_related("project__owner").get(pk=run_id)
    if run.is_terminal:
        return
    stage = run.stages.get(name=stage_name)
    spec = STAGE_BY_NAME[stage_name]
    if stage.status != JobStage.Status.SUCCEEDED:
        stage.status, stage.attempts, stage.error = JobStage.Status.RUNNING, stage.attempts + 1, ""
        stage.save(update_fields=["status", "attempts", "error", "updated_at"])
        if run.status != PipelineRun.Status.RUNNING:
            run.status = PipelineRun.Status.RUNNING
            run.started_at = run.started_at or timezone.now()
            run.save(update_fields=["status", "started_at", "updated_at"])
        t0 = time.monotonic()
        try:
            spec.func(StageContext(run=run, stage=stage))
        except PipelineError as exc:
            if exc.transient and stage.attempts < MAX_ATTEMPTS:
                stage.status, stage.error, stage.transient_error = JobStage.Status.PENDING, str(exc), True
                stage.save(update_fields=["status", "error", "transient_error", "updated_at"])
                raise self.retry(exc=exc, countdown=min(300, 5 * 2 ** stage.attempts))
            return _fail(run, stage, str(exc), exc.transient)
        except Exception as exc:  # noqa: BLE001 - last-resort guard; details are logged
            log.exception("Unexpected error in stage %s of run %s", stage_name, run_id)
            return _fail(run, stage, f"Unexpected error: {exc.__class__.__name__}", False)
        stage.status, stage.progress = JobStage.Status.SUCCEEDED, 100
        stage.duration_ms = int((time.monotonic() - t0) * 1000)
        stage.save(update_fields=["status", "progress", "duration_ms", "updated_at"])

    run.refresh_from_db(fields=["status"])
    if run.is_terminal:  # canceled while the stage was running
        return
    names = [s.name for s in STAGES]
    idx = names.index(stage_name)
    if idx + 1 < len(names):
        services.dispatch(run, names[idx + 1])
    else:
        services.finish_success(run)


def _fail(run, stage, message, transient):
    stage.status, stage.error, stage.transient_error = JobStage.Status.FAILED, message, transient
    stage.save(update_fields=["status", "error", "transient_error", "updated_at"])
    run.refresh_from_db()
    if not run.is_terminal:
        services.finish_failure(run, stage.name, message)
