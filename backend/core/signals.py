"""Remove stored files when their database rows are deleted."""
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.dubbing.models import DubbedSegment
from apps.media.models import MediaAsset
from apps.rendering.models import RenderOutput
from apps.subtitles.models import SubtitleTrack

_FILE_FIELDS = {
    MediaAsset: ["file"], RenderOutput: ["file"], SubtitleTrack: ["file"],
    DubbedSegment: ["raw_audio", "synced_audio"],
}


def _cleanup(sender, instance, **kwargs):
    for name in _FILE_FIELDS[sender]:
        f = getattr(instance, name)
        if f:
            f.delete(save=False)


for _model in _FILE_FIELDS:
    post_delete.connect(_cleanup, sender=_model, dispatch_uid=f"cleanup-{_model.__name__}")
