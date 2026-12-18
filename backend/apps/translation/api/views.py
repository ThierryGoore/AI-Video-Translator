from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.translation.models import TranslatedSegment
from core.permissions import owned_project


class TranslatedSerializer(serializers.ModelSerializer):
    start_ms = serializers.IntegerField(source="segment.start_ms")
    end_ms = serializers.IntegerField(source="segment.end_ms")
    source_text = serializers.CharField(source="segment.text")
    speaker = serializers.CharField(source="segment.speaker.label", default=None)

    class Meta:
        model = TranslatedSegment
        fields = ["id", "start_ms", "end_ms", "source_text", "text", "speaker", "provider", "version"]


class TranslationView(APIView):
    def get(self, request, project_id):
        project = owned_project(request, project_id)
        qs = TranslatedSegment.objects.filter(segment__project=project).select_related("segment__speaker") \
            .order_by("segment__start_ms", "segment__index")
        return Response(TranslatedSerializer(qs, many=True).data)
