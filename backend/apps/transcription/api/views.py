from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.transcription.models import TranscriptSegment
from core.permissions import owned_project


class TranscriptSegmentSerializer(serializers.ModelSerializer):
    speaker = serializers.CharField(source="speaker.label", default=None)

    class Meta:
        model = TranscriptSegment
        fields = ["id", "index", "start_ms", "end_ms", "text", "speaker", "confidence"]


class TranscriptView(APIView):
    def get(self, request, project_id):
        project = owned_project(request, project_id)
        qs = project.segments.select_related("speaker").order_by("start_ms", "index")
        return Response(TranscriptSegmentSerializer(qs, many=True).data)
