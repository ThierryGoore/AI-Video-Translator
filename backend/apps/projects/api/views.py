from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.media.services import validate_and_create_source
from apps.projects.models import Project
from core.permissions import owned_project

from .serializers import ProjectSerializer, UploadSerializer


class ProjectList(ListCreateAPIView):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return Project.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ProjectDetail(RetrieveUpdateDestroyAPIView):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return Project.objects.filter(owner=self.request.user)


@extend_schema(request={"multipart/form-data": UploadSerializer}, responses={201: ProjectSerializer})
class ProjectUpload(APIView):
    """Upload (or replace) the source video. The file is validated with ffprobe."""

    parser_classes = [MultiPartParser]

    def post(self, request, project_id):
        project = owned_project(request, project_id)
        if project.runs.filter(status__in=["pending", "running"]).exists():
            return Response({"detail": "A run is in progress."}, status=status.HTTP_409_CONFLICT)
        ser = UploadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        validate_and_create_source(project, ser.validated_data["file"])
        return Response(ProjectSerializer(project).data, status=status.HTTP_201_CREATED)
