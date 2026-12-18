import os
import tempfile
import textwrap

from django.core.files import File

from apps.translation.models import TranslatedSegment

from .models import SubtitleTrack

MAX_CHARS = 42
MAX_LINES = 2
MIN_CUE_MS = 1000


def _ts(ms: int, sep: str) -> str:
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{milli:03d}"


def build_cues(items):
    """items: iterable of (start_ms, end_ms, text) -> list of (start, end, [lines])."""
    cues = []
    for start, end, text in items:
        lines = textwrap.wrap(text.strip(), MAX_CHARS) or [""]
        chunks = [lines[i:i + MAX_LINES] for i in range(0, len(lines), MAX_LINES)]
        total = sum(len(" ".join(c)) for c in chunks) or 1
        parts = [round((end - start) * len(" ".join(c)) / total) for c in chunks]
        for i in range(len(parts)):  # lift too-short cues by borrowing from the longest one
            need = MIN_CUE_MS - parts[i]
            j = max(range(len(parts)), key=parts.__getitem__)
            if need > 0 and j != i and parts[j] - need >= MIN_CUE_MS:
                parts[j] -= need
                parts[i] = MIN_CUE_MS
        cursor = start
        for chunk, part in zip(chunks, parts):
            cues.append([cursor, cursor + part, chunk])
            cursor += part
        cues[-1][1] = end
    for i, cue in enumerate(cues):  # enforce minimum duration without overlapping next cue
        limit = cues[i + 1][0] if i + 1 < len(cues) else cue[0] + MIN_CUE_MS
        if cue[1] - cue[0] < MIN_CUE_MS:
            cue[1] = min(cue[0] + MIN_CUE_MS, max(limit, cue[1]))
    return [tuple(c) for c in cues]


def to_srt(cues) -> str:
    return "\n".join(f"{i}\n{_ts(s, ',')} --> {_ts(e, ',')}\n" + "\n".join(lines) + "\n"
                     for i, (s, e, lines) in enumerate(cues, 1))


def to_vtt(cues) -> str:
    body = "\n".join(f"{_ts(s, '.')} --> {_ts(e, '.')}\n" + "\n".join(lines) + "\n" for s, e, lines in cues)
    return "WEBVTT\n\n" + body


def run_subtitles(ctx):
    project = ctx.project
    items = TranslatedSegment.objects.filter(segment__project=project).select_related("segment") \
        .order_by("segment__start_ms", "segment__index")
    cues = build_cues((t.segment.start_ms, t.segment.end_ms, t.text) for t in items)
    SubtitleTrack.objects.filter(run=ctx.run).delete()
    with tempfile.TemporaryDirectory() as tmp:
        for fmt, render in (("srt", to_srt), ("vtt", to_vtt)):
            path = os.path.join(tmp, f"subtitles.{fmt}")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(render(cues))
            track = SubtitleTrack(project=project, run=ctx.run, language=project.target_lang, format=fmt)
            with open(path, "rb") as fh:
                track.file.save(f"{project.target_lang}.{fmt}", File(fh), save=False)
            track.save()
    ctx.progress(100)
