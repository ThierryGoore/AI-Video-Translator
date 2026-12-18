from django.conf import settings

from core.exceptions import PermanentError
from providers.base import Voice
from providers.http import post_json

_VOICES = ["alloy", "ash", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer"]


class OpenAITTSProvider:
    """OpenAI speech API. Voices are multilingual, so they are offered for every language."""

    name = "openai-tts"

    def list_voices(self, language):
        return [Voice(v, language, v) for v in _VOICES]

    def synthesize(self, text, voice_id, language, out_path):
        if not settings.OPENAI_API_KEY:
            raise PermanentError("OPENAI_API_KEY is not configured")
        resp = post_json(
            "https://api.openai.com/v1/audio/speech",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"model": settings.OPENAI_TTS_MODEL, "voice": voice_id, "input": text, "response_format": "wav"},
        )
        with open(out_path, "wb") as fh:
            fh.write(resp.content)
