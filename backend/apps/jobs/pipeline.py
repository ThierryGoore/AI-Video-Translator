"""Ordered pipeline definition. Each stage is idempotent and persists its own artefacts."""
from dataclasses import dataclass

from django.conf import settings

from apps.dubbing.services import run_synchronization, run_tts
from apps.rendering.services import run_rendering
from apps.speakers.services import run_diarization
from apps.subtitles.services import run_subtitles
from apps.transcription.services import run_ingest, run_segmentation, run_transcription
from apps.translation.services import run_translation


@dataclass(frozen=True)
class StageSpec:
    name: str
    queue_kind: str  # "cpu" | "gpu"
    func: object

    @property
    def queue(self):
        return settings.GPU_QUEUE if self.queue_kind == "gpu" else settings.CPU_QUEUE


STAGES = [
    StageSpec("ingest", "cpu", run_ingest),
    StageSpec("transcription", "gpu", run_transcription),
    StageSpec("diarization", "gpu", run_diarization),
    StageSpec("segmentation", "cpu", run_segmentation),
    StageSpec("translation", "cpu", run_translation),
    StageSpec("tts", "gpu", run_tts),
    StageSpec("synchronization", "gpu", run_synchronization),  # may re-run TTS to shorten lines
    StageSpec("subtitles", "cpu", run_subtitles),
    StageSpec("rendering", "cpu", run_rendering),
]
STAGE_BY_NAME = {s.name: s for s in STAGES}
