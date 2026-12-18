from django.conf import settings

from core.exceptions import PermanentError
from providers.base import SpeakerTurn

_PIPE = {}


class PyannoteDiarizationProvider:
    name = "pyannote"

    def _pipeline(self):
        if "p" not in _PIPE:
            if not settings.HF_TOKEN:
                raise PermanentError("HF_TOKEN is required for pyannote diarization")
            try:
                from pyannote.audio import Pipeline
            except ImportError as exc:
                raise PermanentError("pyannote.audio is not installed on this worker") from exc
            pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=settings.HF_TOKEN)
            try:
                import torch

                if torch.cuda.is_available():
                    pipe.to(torch.device("cuda"))
            except ImportError:
                pass
            _PIPE["p"] = pipe
        return _PIPE["p"]

    def diarize(self, audio_path: str) -> list:
        diarization = self._pipeline()(audio_path)
        return [
            SpeakerTurn(label, int(turn.start * 1000), int(turn.end * 1000))
            for turn, _, label in diarization.itertracks(yield_label=True)
        ]
