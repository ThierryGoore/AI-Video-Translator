from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.rendering.models import RenderOutput
from core.downloads import file_response
from core.permissions import owned_project


class OutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = RenderOutput
        fields = ["id", "run", "size_bytes", "duration_ms", "options", "created_at"]


class OutputList(APIView):
    def get(self, request, project_id):
        project = owned_project(request, project_id)
        return Response(OutputSerializer(project.outputs.all(), many=True).data)


class OutputDownload(APIView):
    def get(self, request, project_id, output_id):
        project = owned_project(request, project_id)
        out = get_object_or_404(RenderOutput, pk=output_id, project=project)
        return file_response(out.file, f"{project.title}_{project.target_lang}.mp4", "video/mp4")
