from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.billing.api.views import BalanceView
from apps.jobs.api import urls as jobs_urls
from apps.notifications.api.views import NotificationList, NotificationRead
from apps.projects.api import urls as projects_urls
from apps.rendering.api.views import OutputDownload, OutputList
from apps.speakers.api.views import SpeakerDetail, SpeakerList
from apps.subtitles.api.views import SubtitleView
from apps.transcription.api.views import TranscriptView
from apps.translation.api.views import TranslationView
from apps.voices.api.views import LanguageList, VoiceList

api = [
    path("", include("apps.accounts.api.urls")),
    path("", include(projects_urls)),
    path("", include(jobs_urls)),
    path("projects/<uuid:project_id>/transcript/", TranscriptView.as_view()),
    path("projects/<uuid:project_id>/translation/", TranslationView.as_view()),
    path("projects/<uuid:project_id>/speakers/", SpeakerList.as_view()),
    path("projects/<uuid:project_id>/speakers/<uuid:pk>/", SpeakerDetail.as_view()),
    path("projects/<uuid:project_id>/subtitles/", SubtitleView.as_view()),
    path("projects/<uuid:project_id>/outputs/", OutputList.as_view()),
    path("projects/<uuid:project_id>/outputs/<uuid:output_id>/download", OutputDownload.as_view()),
    path("voices/", VoiceList.as_view()),
    path("languages/", LanguageList.as_view()),
    path("notifications/", NotificationList.as_view()),
    path("notifications/<uuid:pk>/read", NotificationRead.as_view()),
    path("billing/balance/", BalanceView.as_view()),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("healthz", lambda r: __import__("django.http", fromlist=["JsonResponse"]).JsonResponse({"ok": True})),
]
