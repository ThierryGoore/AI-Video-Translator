"""Test doubles for AI providers. Referenced ONLY by config.settings.test."""
import subprocess

from django.conf import settings

from apps.media.ffmpeg import probe
from core.exceptions import PermanentError, TransientError
from providers.base import RawSegment, SpeakerTurn, TranscriptionResult, Voice


class FakeTranscription:
    name = "fake-transcription"
    fail_with = None

    def transcribe(self, audio_path, language):
        if type(self).fail_with:
            raise type(self).fail_with
        d = probe(audio_path).duration_ms
        third = d // 3
        texts = ["Hello and welcome to this test.", "This is the second sentence of the video.", "And this is the final one."]
        return TranscriptionResult("en", [RawSegment(i * third, (i + 1) * third - 200, t, 0.9) for i, t in enumerate(texts)])


class FakeDiarization:
    name = "fake-diarization"

    def diarize(self, audio_path):
        d = probe(audio_path).duration_ms
        return [SpeakerTurn("SPEAKER_00", 0, d // 3), SpeakerTurn("SPEAKER_01", d // 3, d)]


class FakeTranslation:
    name = "fake-translation"
    calls = 0
    transient_failures = 0

    def translate(self, texts, source_lang, target_lang, context=(), max_chars=None):
        cls = type(self)
        cls.calls += 1
        if cls.transient_failures > 0:
            cls.transient_failures -= 1
            raise TransientError("temporary outage")
        out = []
        for i, t in enumerate(texts):
            s = f"[{target_lang}] {t}"
            if max_chars and max_chars[i] and len(s) > max_chars[i]:
                s = s[: max_chars[i]].rsplit(" ", 1)[0]
            out.append(s)
        return out


class FakeTTS:
    name = "fake-tts"
    fail_with = None
    chars_per_second = 12

    def list_voices(self, language):
        return [Voice("v1", language, "Voice 1"), Voice("v2", language, "Voice 2")]

    def synthesize(self, text, voice_id, language, out_path):
        if type(self).fail_with:
            raise type(self).fail_with
        dur = max(0.5, len(text) / type(self).chars_per_second)
        subprocess.run([settings.FFMPEG_BIN, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency=440:duration={dur}", "-ar", "22050", "-ac", "1", out_path], check=True)
