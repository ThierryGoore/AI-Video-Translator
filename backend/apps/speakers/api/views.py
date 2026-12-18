from rest_framework import serializers
from rest_framework.generics import ListAPIView, UpdateAPIView

from apps.speakers.models import Speaker
from apps.voices.models import VoiceProfile
from core.permissions import owned_project


class SpeakerSerializer(serializers.ModelSerializer):
    voice = serializers.PrimaryKeyRelatedField(queryset=VoiceProfile.objects.all(), allow_null=True, required=False)

    class Meta:
        model = Speaker
        fields = ["id", "label", "name", "voice"]
        read_only_fields = ["id", "label"]

    def validate_voice(self, voice):
        if voice and voice.language != self.instance.project.target_lang:
            raise serializers.ValidationError("Voice language does not match the project's target language.")
        return voice


class SpeakerList(ListAPIView):
    serializer_class = SpeakerSerializer
    pagination_class = None

    def get_queryset(self):
        return owned_project(self.request, self.kwargs["project_id"]).speakers.all()


class SpeakerDetail(UpdateAPIView):
    serializer_class = SpeakerSerializer
    http_method_names = ["patch", "options"]

    def get_queryset(self):
        return Speaker.objects.filter(project=owned_project(self.request, self.kwargs["project_id"]))
