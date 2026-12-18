import json
import time

from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.jobs import services
from apps.jobs.models import PipelineRun
from core.permissions import owned_project

from .serializers import RunCreateSerializer, RunSerializer


def _run(request, project_id, run_id):
    project = owned_project(request, project_id)
    return get_object_or_404(PipelineRun.objects.prefetch_related("stages"), pk=run_id, project=project)


class RunList(APIView):
    @extend_schema(responses=RunSerializer(many=True))
    def get(self, request, project_id):
        project = owned_project(request, project_id)
        runs = project.runs.prefetch_related("stages")
        return Response(RunSerializer(runs, many=True).data)

    @extend_schema(request=RunCreateSerializer, responses={201: RunSerializer})
    def post(self, request, project_id):
        project = owned_project(request, project_id)
        opts = RunCreateSerializer(data=request.data)
        opts.is_valid(raise_exception=True)
        run = services.create_run(project, opts.validated_data)
        run = PipelineRun.objects.prefetch_related("stages").get(pk=run.pk)
        return Response(RunSerializer(run).data, status=status.HTTP_201_CREATED)


class RunDetail(APIView):
    @extend_schema(responses=RunSerializer)
    def get(self, request, project_id, run_id):
        return Response(RunSerializer(_run(request, project_id, run_id)).data)


class RunCancel(APIView):
    @extend_schema(request=None, responses=RunSerializer)
    def post(self, request, project_id, run_id):
        run = _run(request, project_id, run_id)
        services.cancel_run(run)
        return Response(RunSerializer(_run(request, project_id, run_id)).data)


class RunRetry(APIView):
    @extend_schema(request=None, responses=RunSerializer)
    def post(self, request, project_id, run_id):
        run = _run(request, project_id, run_id)
        services.retry_run(run)
        return Response(RunSerializer(_run(request, project_id, run_id)).data, status=status.HTTP_202_ACCEPTED)


class RunEvents(APIView):
    """Server-Sent Events: emits the run snapshot whenever it changes; closes when terminal.

    Serve behind a threaded/async server (gunicorn --threads or uvicorn): each open stream holds a worker.
    """

    @extend_schema(responses={200: None})
    def get(self, request, project_id, run_id):
        _run(request, project_id, run_id)  # ownership check

        def stream():
            last, idle = None, 0
            while True:
                run = PipelineRun.objects.prefetch_related("stages").get(pk=run_id)
                payload = json.dumps(RunSerializer(run).data, default=str)
                if payload != last:
                    last, idle = payload, 0
                    yield f"event: run\ndata: {payload}\n\n"
                else:
                    idle += 1
                    if idle % 15 == 0:
                        yield ": keep-alive\n\n"
                if run.is_terminal:
                    return
                time.sleep(1)

        resp = StreamingHttpResponse(stream(), content_type="text/event-stream")
        resp["Cache-Control"] = "no-cache"
        resp["X-Accel-Buffering"] = "no"
        return resp
