from django.conf import settings
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.voices.models import VoiceProfile
from apps.voices.services import sync_voices


class VoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoiceProfile
        fields = ["id", "voice_id", "language", "gender", "label"]


class VoiceList(ListAPIView):
    serializer_class = VoiceSerializer
    pagination_class = None

    def get_queryset(self):
        lang = self.request.query_params.get("lang")
        if lang not in settings.SUPPORTED_LANGUAGES:
            return VoiceProfile.objects.none()
        return sync_voices(lang)


class LanguageList(APIView):
    def get(self, request):
        return Response([{"code": c, "name": n} for c, n in settings.SUPPORTED_LANGUAGES.items()])
