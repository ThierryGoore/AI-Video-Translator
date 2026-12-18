from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.subtitles.models import SubtitleTrack
from core.downloads import file_response
from core.permissions import owned_project


class SubtitleView(APIView):
    """Latest subtitles. `?format=srt|vtt` downloads the file; no format lists available tracks."""

    def get(self, request, project_id):
        project = owned_project(request, project_id)
        fmt = request.query_params.get("format")
        tracks = project.subtitle_tracks.order_by("-created_at")
        if not fmt:
            return Response([{"id": str(t.id), "language": t.language, "format": t.format, "created_at": t.created_at}
                             for t in tracks])
        if fmt not in ("srt", "vtt"):
            raise serializers.ValidationError({"format": "Use srt or vtt."})
        track = tracks.filter(format=fmt).first()
        if not track:
            raise NotFound("No subtitles generated yet.")
        return file_response(track.file, f"{project.title}.{track.language}.{fmt}",
                             "application/x-subrip" if fmt == "srt" else "text/vtt")
