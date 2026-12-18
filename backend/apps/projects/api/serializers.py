from django.conf import settings
from rest_framework import serializers

from apps.media.models import MediaAsset
from apps.projects.models import Project


class ProjectSerializer(serializers.ModelSerializer):
    source_asset = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["id", "title", "source_lang", "target_lang", "status", "source_asset", "created_at", "updated_at"]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def get_source_asset(self, obj):
        a = obj.assets.filter(kind=MediaAsset.Kind.SOURCE_VIDEO).first()
        return {"id": str(a.id), "name": a.original_name, "duration_ms": a.duration_ms, "size_bytes": a.size_bytes} if a else None

    def validate_target_lang(self, v):
        if v not in settings.SUPPORTED_LANGUAGES:
            raise serializers.ValidationError("Unsupported language.")
        return v

    def validate_source_lang(self, v):
        if v != "auto" and v not in settings.SUPPORTED_LANGUAGES:
            raise serializers.ValidationError("Unsupported language.")
        return v

    def validate(self, attrs):
        src = attrs.get("source_lang", getattr(self.instance, "source_lang", "auto"))
        tgt = attrs.get("target_lang", getattr(self.instance, "target_lang", None))
        if src == tgt:
            raise serializers.ValidationError("Source and target languages must differ.")
        if self.instance and self.instance.runs.filter(status__in=["pending", "running"]).exists():
            raise serializers.ValidationError("The project cannot be modified while a run is in progress.")
        return attrs


class UploadSerializer(serializers.Serializer):
    file = serializers.FileField()
