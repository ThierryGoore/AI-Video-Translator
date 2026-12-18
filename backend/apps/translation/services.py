from django.db import transaction

from providers.registry import get_provider
from providers.translation.languages import CHARS_PER_SECOND

from .models import TranslatedSegment

BATCH = 12
CONTEXT = 3
LENGTH_SLACK = 1.15


def max_chars_for(duration_ms: int, target_lang: str) -> int:
    return max(10, int(duration_ms / 1000 * CHARS_PER_SECOND.get(target_lang, 15) * LENGTH_SLACK))


def run_translation(ctx):
    project = ctx.project
    segments = list(project.segments.order_by("start_ms", "index"))
    provider = get_provider("translation")
    results = []
    for i in range(0, len(segments), BATCH):
        batch = segments[i:i + BATCH]
        context = [s.text for s in segments[max(0, i - CONTEXT):i]]
        out = provider.translate(
            [s.text for s in batch], project.source_lang, project.target_lang, context=context,
            max_chars=[max_chars_for(s.duration_ms, project.target_lang) for s in batch],
        )
        results.extend(out)
        ctx.progress(100 * min(i + BATCH, len(segments)) // len(segments))
    with transaction.atomic():
        TranslatedSegment.objects.filter(segment__project=project).delete()
        TranslatedSegment.objects.bulk_create([
            TranslatedSegment(segment=seg, text=text.strip() or seg.text, provider=provider.name)
            for seg, text in zip(segments, results)
        ])
