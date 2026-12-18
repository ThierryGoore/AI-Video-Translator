from django.db import transaction

from apps.media.ffmpeg import extract_audio, probe
from apps.media.models import MediaAsset
from apps.media.services import store_asset
from core.exceptions import PermanentError
from core.storage import local_path
from providers.registry import get_provider

from .models import TranscriptSegment
from .segmentation import Seg, regroup


def run_ingest(ctx):
    import os
    import tempfile

    src = ctx.project.assets.filter(kind=MediaAsset.Kind.SOURCE_VIDEO).first()
    if not src:
        raise PermanentError("No source video uploaded for this project")
    with local_path(src.file) as path, tempfile.TemporaryDirectory() as tmp:
        info = probe(path)
        if not info.has_audio:
            raise PermanentError("Source video has no audio stream")
        wav = os.path.join(tmp, "audio.wav")
        extract_audio(path, wav)
        ctx.project.assets.filter(kind=MediaAsset.Kind.AUDIO).delete()
        store_asset(ctx.project, MediaAsset.Kind.AUDIO, wav, "audio.wav", duration_ms=info.duration_ms)
    ctx.progress(100)


def run_transcription(ctx):
    project = ctx.project
    audio = project.assets.filter(kind=MediaAsset.Kind.AUDIO).first()
    if not audio:
        raise PermanentError("Extracted audio is missing; ingest must run first")
    provider = get_provider("transcription")
    language = None if project.source_lang == "auto" else project.source_lang
    with local_path(audio.file) as path:
        result = provider.transcribe(path, language)
    if not result.segments:
        raise PermanentError("No speech was detected in the video")
    if project.source_lang == "auto":
        project.source_lang = result.language
        project.save(update_fields=["source_lang", "updated_at"])
    if project.source_lang == project.target_lang:
        raise PermanentError("Source and target languages are identical")
    with transaction.atomic():
        project.segments.all().delete()
        TranscriptSegment.objects.bulk_create([
            TranscriptSegment(project=project, index=i, start_ms=s.start_ms, end_ms=max(s.end_ms, s.start_ms + 1),
                              text=s.text, confidence=s.confidence)
            for i, s in enumerate(result.segments)
        ])
    ctx.progress(100)


def run_segmentation(ctx):
    project = ctx.project
    rows = list(project.segments.order_by("start_ms", "index"))
    segs = [Seg(r.start_ms, r.end_ms, r.text, r.speaker_id, r.confidence) for r in rows]
    new = regroup(segs)
    with transaction.atomic():
        project.segments.all().delete()
        TranscriptSegment.objects.bulk_create([
            TranscriptSegment(project=project, index=i, start_ms=s.start_ms, end_ms=s.end_ms,
                              text=s.text, speaker_id=s.speaker_id, confidence=s.confidence)
            for i, s in enumerate(new)
        ])
    ctx.progress(100)
