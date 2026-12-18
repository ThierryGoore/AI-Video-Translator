from django.conf import settings
from django.utils.module_loading import import_string

KINDS = ("transcription", "diarization", "translation", "tts")


def get_provider(kind: str):
    """Instantiate the provider configured in settings.AI_PROVIDERS[kind]."""
    if kind not in KINDS:
        raise ValueError(f"Unknown provider kind: {kind}")
    dotted = settings.AI_PROVIDERS[kind]
    return import_string(dotted)()


def provider_names() -> dict:
    return {k: get_provider(k).name for k in KINDS}
