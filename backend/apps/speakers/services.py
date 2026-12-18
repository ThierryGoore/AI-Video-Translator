from django.db import transaction

from apps.media.models import MediaAsset
from core.exceptions import PermanentError
from core.storage import local_path
from providers.registry import get_provider

from .models import Speaker


def assign_speakers(segments, turns):
    """Map each segment to the speaker label with the largest temporal overlap."""
    result = {}
    for seg in segments:
        overlap: dict = {}
        for t in turns:
            o = min(seg.end_ms, t.end_ms) - max(seg.start_ms, t.start_ms)
            if o > 0:
                overlap[t.speaker] = overlap.get(t.speaker, 0) + o
        if overlap:
            result[seg.id] = max(overlap, key=overlap.get)
        elif turns:  # no overlap (silence gap): nearest turn by midpoint distance
            mid = (seg.start_ms + seg.end_ms) / 2
            nearest = min(turns, key=lambda t: abs((t.start_ms + t.end_ms) / 2 - mid))
            result[seg.id] = nearest.speaker
    return result


def run_diarization(ctx):
    project = ctx.project
    segments = list(project.segments.all())
    if not segments:
        raise PermanentError("No transcript segments to attribute to speakers")
    provider = get_provider("diarization")
    audio = project.assets.filter(kind=MediaAsset.Kind.AUDIO).first()
    with local_path(audio.file) as path:
        turns = provider.diarize(path)
    mapping = assign_speakers(segments, turns) if turns else {s.id: "SPEAKER_00" for s in segments}
    with transaction.atomic():
        speakers = {}
        for label in sorted(set(mapping.values())):
            speakers[label], _ = Speaker.objects.get_or_create(project=project, label=label)
        for seg in segments:
            seg.speaker = speakers[mapping[seg.id]]
        type(segments[0]).objects.bulk_update(segments, ["speaker"])
    ctx.progress(100)
