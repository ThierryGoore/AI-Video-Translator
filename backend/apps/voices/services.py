from apps.speakers.models import Speaker
from core.exceptions import PermanentError
from providers.registry import get_provider

from .models import VoiceProfile


def sync_voices(language: str):
    """Mirror the active TTS provider's voices for `language` into the database."""
    provider = get_provider("tts")
    voices = provider.list_voices(language)
    for v in voices:
        VoiceProfile.objects.update_or_create(
            provider=provider.name, voice_id=v.voice_id, language=language,
            defaults={"gender": v.gender, "label": v.label},
        )
    return VoiceProfile.objects.filter(provider=provider.name, language=language)


def assign_default_voices(project):
    """Give every speaker without a (valid) voice one from the target language, round-robin."""
    voices = list(sync_voices(project.target_lang).order_by("voice_id"))
    if not voices:
        raise PermanentError(f"No TTS voice available for language '{project.target_lang}'")
    valid_ids = {v.id for v in voices}
    for i, speaker in enumerate(Speaker.objects.filter(project=project).order_by("label")):
        if speaker.voice_id not in valid_ids:
            speaker.voice = voices[i % len(voices)]
            speaker.save(update_fields=["voice", "updated_at"])
