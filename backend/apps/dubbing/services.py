import os
import tempfile
from dataclasses import dataclass

from django.conf import settings

from apps.media.ffmpeg import probe, run_ffmpeg
from apps.translation.models import TranslatedSegment
from apps.voices.services import assign_default_voices
from core.exceptions import PermanentError
from core.storage import local_path, save_local_file
from providers.registry import get_provider
from providers.translation.languages import CHARS_PER_SECOND

from .models import DubbedSegment

MIN_TEMPO = 0.85
MAX_TEMPO = 1.25
DUB_SAMPLE_RATE = 24000
TAIL_ALLOWANCE_MS = 2000  # extra room after the last segment


@dataclass(frozen=True)
class SyncPlan:
    tempo: float
    final_ms: int
    overflow: bool


def plan_sync(raw_ms: int, slot_ms: int, window_ms: int) -> SyncPlan:
    """Decide the playback tempo for a TTS clip.

    slot_ms   = original speech duration; window_ms = time until the next segment starts.
    Tempo is clamped to [MIN_TEMPO, MAX_TEMPO]; if the clip still exceeds its window it is
    flagged `overflow` (it will overlap the next segment slightly rather than distort speech).
    """
    slot_ms = max(slot_ms, 1)
    tempo = min(MAX_TEMPO, max(MIN_TEMPO, raw_ms / slot_ms))
    final = round(raw_ms / tempo)
    return SyncPlan(tempo=tempo, final_ms=final, overflow=final > max(window_ms, slot_ms))


def _synthesize_to_asset(tts, translated, speaker_voice, language, tmp):
    wav = os.path.join(tmp, f"{translated.id}.wav")
    tts.synthesize(translated.text, speaker_voice.voice_id, language, wav)
    if not os.path.exists(wav) or os.path.getsize(wav) == 0:
        raise PermanentError("TTS provider produced no audio")
    info = probe(wav)
    if not info.has_audio or info.duration_ms <= 0:
        raise PermanentError("TTS provider produced an unreadable audio file")
    return wav, info.duration_ms


def run_tts(ctx):
    project = ctx.project
    assign_default_voices(project)
    tts = get_provider("tts")
    items = list(
        TranslatedSegment.objects.filter(segment__project=project)
        .select_related("segment__speaker__voice").order_by("segment__start_ms", "segment__index")
    )
    DubbedSegment.objects.filter(translated__segment__project=project).delete()
    with tempfile.TemporaryDirectory() as tmp:
        for i, tr in enumerate(items):
            voice = tr.segment.speaker.voice
            wav, dur = _synthesize_to_asset(tts, tr, voice, project.target_lang, tmp)
            dub = DubbedSegment(translated=tr, raw_duration_ms=dur)
            save_local_file("raw_audio", dub, wav, f"{tr.id}.wav")
            dub.save()
            ctx.progress(100 * (i + 1) // len(items))


def _try_shorten(ctx, tr, dub, ratio, tts, translator, tmp):
    """One attempt to get a shorter translation + new TTS clip. Returns True if it helped."""
    project = ctx.project
    target = int(len(tr.text) / ratio)
    new = translator.translate([tr.text], project.source_lang, project.target_lang,
                               context=[tr.segment.text], max_chars=[max(target, 5)])[0].strip()
    if not new or new == tr.text or len(new) >= len(tr.text):
        return False
    wav, dur = _synthesize_to_asset(tts, type("T", (), {"id": tr.id, "text": new}), tr.segment.speaker.voice,
                                    project.target_lang, tmp)
    if dur >= dub.raw_duration_ms:
        return False
    tr.text, tr.version = new, tr.version + 1
    tr.save(update_fields=["text", "version", "updated_at"])
    dub.raw_audio.delete(save=False)
    save_local_file("raw_audio", dub, wav, f"{tr.id}-v{tr.version}.wav")
    dub.raw_duration_ms = dur
    return True


def run_synchronization(ctx):
    project = ctx.project
    dubs = list(
        DubbedSegment.objects.filter(translated__segment__project=project)
        .select_related("translated__segment__speaker__voice")
        .order_by("translated__segment__start_ms", "translated__segment__index")
    )
    if not dubs:
        raise PermanentError("No synthesized audio to synchronize")
    tts, translator = get_provider("tts"), get_provider("translation")
    with tempfile.TemporaryDirectory() as tmp:
        for i, dub in enumerate(dubs):
            tr = dub.translated
            seg = tr.segment
            slot = seg.duration_ms
            nxt = dubs[i + 1].translated.segment.start_ms if i + 1 < len(dubs) else seg.end_ms + TAIL_ALLOWANCE_MS
            window = max(nxt - seg.start_ms, slot)
            ratio = dub.raw_duration_ms / max(slot, 1)
            if ratio > MAX_TEMPO:
                _try_shorten(ctx, tr, dub, ratio, tts, translator, tmp)
            plan = plan_sync(dub.raw_duration_ms, slot, window)
            out = os.path.join(tmp, f"{dub.id}-sync.wav")
            with local_path(dub.raw_audio) as raw:
                run_ffmpeg(["-i", raw, "-filter:a", f"atempo={plan.tempo:.4f}", "-ac", 1,
                            "-ar", DUB_SAMPLE_RATE, "-c:a", "pcm_s16le", out])
            if dub.synced_audio:
                dub.synced_audio.delete(save=False)
            save_local_file("synced_audio", dub, out, f"{dub.id}-sync.wav")
            dub.tempo, dub.final_duration_ms = plan.tempo, plan.final_ms
            dub.start_ms, dub.overflow = seg.start_ms, plan.overflow
            dub.save()
            ctx.progress(100 * (i + 1) // len(dubs))
