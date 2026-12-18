from rest_framework import serializers

from apps.jobs.models import JobStage, PipelineRun


class JobStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobStage
        fields = ["name", "order", "status", "progress", "attempts", "error", "transient_error", "duration_ms"]


class RunSerializer(serializers.ModelSerializer):
    stages = JobStageSerializer(many=True, read_only=True)
    progress = serializers.SerializerMethodField()

    class Meta:
        model = PipelineRun
        fields = ["id", "status", "progress", "error", "credits_reserved", "started_at", "finished_at", "created_at", "stages"]

    def get_progress(self, run):
        stages = list(run.stages.all())
        return sum(s.progress for s in stages) // len(stages) if stages else 0


class RunCreateSerializer(serializers.Serializer):
    burn_subtitles = serializers.BooleanField(default=False)
    keep_original_audio = serializers.BooleanField(default=True)
