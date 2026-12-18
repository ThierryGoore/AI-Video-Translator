from typing import Optional

from django.conf import settings

from core.exceptions import PermanentError
from providers.base import RawSegment, TranscriptionResult

_MODELS: dict = {}


class FasterWhisperProvider:
    name = "faster-whisper"

    def _model(self):
        key = (settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
        if key not in _MODELS:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise PermanentError("faster-whisper is not installed on this worker") from exc
            _MODELS[key] = WhisperModel(*key[:1], device=key[1], compute_type=key[2])
        return _MODELS[key]

    def transcribe(self, audio_path: str, language: Optional[str]) -> TranscriptionResult:
        segments, info = self._model().transcribe(
            audio_path, language=language, vad_filter=True, beam_size=5
        )
        out = []
        for seg in segments:
            text = seg.text.strip()
            if not text:
                continue
            # avg_logprob is a log-probability; exp() turns it into a 0..1 confidence proxy.
            import math

            conf = math.exp(seg.avg_logprob) if seg.avg_logprob is not None else None
            out.append(RawSegment(int(seg.start * 1000), int(seg.end * 1000), text, conf))
        return TranscriptionResult(language=info.language, segments=out)
