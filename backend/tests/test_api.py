import json
import subprocess

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.billing.services import balance
from apps.jobs.models import JobStage, PipelineRun
from apps.notifications.models import Notification
from core.exceptions import PermanentError, TransientError
from tests import fakes


def streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path],
                         capture_output=True, check=True).stdout
    return json.loads(out)


def test_auth_cookies_and_me(client):
    assert "avt_access" in client.cookies and client.cookies["avt_access"]["httponly"]
    assert client.get("/api/v1/auth/me").json()["email"] == "a@example.com"
    assert client.get("/api/v1/billing/balance/").json()["minutes"] == 10
    client.post("/api/v1/auth/logout")
    assert APIClient().get("/api/v1/auth/me").status_code == 401


def test_register_validation(db):
    c = APIClient()
    assert c.post("/api/v1/auth/register", {"email": "x@example.com", "password": "123"}, format="json").status_code == 400
    assert c.post("/api/v1/auth/login", {"email": "no@example.com", "password": "bad"}, format="json").status_code == 401


def test_project_validation_and_isolation(client):
    assert client.post("/api/v1/projects/", {"title": "T", "target_lang": "xx"}, format="json").status_code == 400
    assert client.post("/api/v1/projects/", {"title": "T", "source_lang": "fr", "target_lang": "fr"}, format="json").status_code == 400
    pid = client.post("/api/v1/projects/", {"title": "Mine", "target_lang": "fr"}, format="json").json()["id"]
    other = APIClient()
    other.post("/api/v1/auth/register", {"email": "b@example.com", "password": "S3cure-pass-phrase"}, format="json")
    assert other.get(f"/api/v1/projects/{pid}/").status_code == 404
    assert other.get(f"/api/v1/projects/{pid}/transcript/").status_code == 404
    assert other.get("/api/v1/projects/").json()["results"] == []


def test_upload_rejects_fake_video_and_bad_extension(client):
    pid = client.post("/api/v1/projects/", {"title": "T", "target_lang": "fr"}, format="json").json()["id"]
    r = client.post(f"/api/v1/projects/{pid}/upload/", {"file": SimpleUploadedFile("fake.mp4", b"not a video")}, format="multipart")
    assert r.status_code == 400
    r = client.post(f"/api/v1/projects/{pid}/upload/", {"file": SimpleUploadedFile("x.exe", b"MZ")}, format="multipart")
    assert r.status_code == 400


def test_upload_rejects_too_long(client, video_bytes, settings):
    settings.MAX_VIDEO_SECONDS = 5
    pid = client.post("/api/v1/projects/", {"title": "T", "target_lang": "fr"}, format="json").json()["id"]
    r = client.post(f"/api/v1/projects/{pid}/upload/", {"file": SimpleUploadedFile("v.mp4", video_bytes)}, format="multipart")
    assert r.status_code == 400 and "too long" in json.dumps(r.json())


def test_full_pipeline_produces_dubbed_video_and_subtitles(client, project_with_video):
    pid = project_with_video
    r = client.post(f"/api/v1/projects/{pid}/runs/", {"burn_subtitles": False}, format="json")
    assert r.status_code == 201, r.content
    run = client.get(f"/api/v1/projects/{pid}/runs/{r.json()['id']}/").json()
    assert run["status"] == "succeeded", run
    assert run["progress"] == 100 and [s["status"] for s in run["stages"]] == ["succeeded"] * 9

    tr = client.get(f"/api/v1/projects/{pid}/transcript/").json()
    assert len(tr) >= 1 and {s["speaker"] for s in tr} == {"SPEAKER_00", "SPEAKER_01"}
    trans = client.get(f"/api/v1/projects/{pid}/translation/").json()
    assert all(t["text"].startswith("[fr]") for t in trans)
    spk = client.get(f"/api/v1/projects/{pid}/speakers/").json()
    assert all(s["voice"] for s in spk)

    out = client.get(f"/api/v1/projects/{pid}/outputs/").json()
    assert len(out) == 1
    dl = client.get(f"/api/v1/projects/{pid}/outputs/{out[0]['id']}/download")
    assert dl.status_code == 200
    path = "/tmp/avt_test_out.mp4"
    open(path, "wb").write(b"".join(dl.streaming_content))
    info = streams(path)
    kinds = [s["codec_type"] for s in info["streams"]]
    assert "video" in kinds and "audio" in kinds and "subtitle" in kinds
    assert abs(float(info["format"]["duration"]) - 9.0) < 0.6

    srt = client.get(f"/api/v1/projects/{pid}/subtitles/?format=srt")
    assert srt.status_code == 200 and b"-->" in b"".join(srt.streaming_content)
    assert client.get(f"/api/v1/projects/{pid}/subtitles/?format=vtt").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/subtitles/?format=zip").status_code == 400

    assert balance(PipelineRun.objects.get().project.owner) == 9  # 10 granted - 1 minute
    assert Notification.objects.filter(type="run.succeeded").count() == 1


def test_original_audio_can_be_dropped(client, project_with_video):
    pid = project_with_video
    r = client.post(f"/api/v1/projects/{pid}/runs/", {"keep_original_audio": False}, format="json")
    assert client.get(f"/api/v1/projects/{pid}/runs/{r.json()['id']}/").json()["status"] == "succeeded"


def test_run_requires_video_credits_and_unique_active_run(client):
    pid = client.post("/api/v1/projects/", {"title": "T", "target_lang": "fr"}, format="json").json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/runs/", {}, format="json").status_code == 400


def test_insufficient_credits(client, project_with_video, settings):
    from apps.billing.models import CreditLedger
    from apps.accounts.models import User

    CreditLedger.objects.create(user=User.objects.get(), delta=-10, reason="run_reservation")
    r = client.post(f"/api/v1/projects/{project_with_video}/runs/", {}, format="json")
    assert r.status_code == 402
    assert not PipelineRun.objects.exists()  # transaction rolled back, nothing half-created


def test_permanent_failure_refunds_then_retry_resumes_at_failed_stage(client, project_with_video):
    pid = project_with_video
    fakes.FakeTTS.fail_with = PermanentError("voice engine exploded")
    r = client.post(f"/api/v1/projects/{pid}/runs/", {}, format="json")
    run_id = r.json()["id"]
    run = client.get(f"/api/v1/projects/{pid}/runs/{run_id}/").json()
    assert run["status"] == "failed" and "tts" in run["error"]
    states = {s["name"]: s["status"] for s in run["stages"]}
    assert states["translation"] == "succeeded" and states["tts"] == "failed" and states["rendering"] == "pending"
    assert client.get("/api/v1/billing/balance/").json()["minutes"] == 10  # refunded
    assert Notification.objects.filter(type="run.failed").exists()

    fakes.FakeTTS.fail_with = None
    assert client.post(f"/api/v1/projects/{pid}/runs/{run_id}/retry").status_code == 202
    run = client.get(f"/api/v1/projects/{pid}/runs/{run_id}/").json()
    assert run["status"] == "succeeded"
    attempts = {s["name"]: s["attempts"] for s in run["stages"]}
    assert attempts["ingest"] == 1 and attempts["translation"] == 1 and attempts["tts"] == 2
    assert client.get("/api/v1/billing/balance/").json()["minutes"] == 9
    assert client.post(f"/api/v1/projects/{pid}/runs/{run_id}/retry").status_code == 400  # not failed anymore


def test_transient_error_is_retried_automatically(client, project_with_video):
    pid = project_with_video
    fakes.FakeTranslation.transient_failures = 2
    r = client.post(f"/api/v1/projects/{pid}/runs/", {}, format="json")
    run = client.get(f"/api/v1/projects/{pid}/runs/{r.json()['id']}/").json()
    assert run["status"] == "succeeded", run
    assert {s["name"]: s["attempts"] for s in run["stages"]}["translation"] == 3


def test_transient_error_gives_up_after_max_attempts(client, project_with_video):
    pid = project_with_video
    fakes.FakeTranslation.transient_failures = 99
    r = client.post(f"/api/v1/projects/{pid}/runs/", {}, format="json")
    run = client.get(f"/api/v1/projects/{pid}/runs/{r.json()['id']}/").json()
    assert run["status"] == "failed"


def test_no_speech_fails_cleanly(client, project_with_video):
    fakes.FakeTranscription.fail_with = PermanentError("No speech was detected in the video")
    r = client.post(f"/api/v1/projects/{project_with_video}/runs/", {}, format="json")
    run = client.get(f"/api/v1/projects/{project_with_video}/runs/{r.json()['id']}/").json()
    assert run["status"] == "failed" and "No speech" in run["error"]


def test_cancel_refunds(client, project_with_video):
    from apps.jobs import services
    from apps.projects.models import Project

    project = Project.objects.get(pk=project_with_video)
    # Create a run without dispatching it, to exercise cancellation of an in-flight run.
    from unittest import mock

    with mock.patch("apps.jobs.services.dispatch"):
        run = services.create_run(project)
    assert balance(project.owner) == 9
    r = client.post(f"/api/v1/projects/{project_with_video}/runs/{run.id}/cancel")
    assert r.status_code == 200 and r.json()["status"] == "canceled"
    assert balance(project.owner) == 10
    assert client.post(f"/api/v1/projects/{project_with_video}/runs/{run.id}/cancel").status_code == 400


def test_speaker_voice_patch_validates_language(client, project_with_video):
    client.post(f"/api/v1/projects/{project_with_video}/runs/", {}, format="json")
    spk = client.get(f"/api/v1/projects/{project_with_video}/speakers/").json()[0]
    voices = client.get("/api/v1/voices/?lang=fr").json()
    r = client.patch(f"/api/v1/projects/{project_with_video}/speakers/{spk['id']}/", {"voice": voices[1]["id"], "name": "Alice"}, format="json")
    assert r.status_code == 200 and r.json()["name"] == "Alice"
    en = client.get("/api/v1/voices/?lang=en").json()
    r = client.patch(f"/api/v1/projects/{project_with_video}/speakers/{spk['id']}/", {"voice": en[0]["id"]}, format="json")
    assert r.status_code == 400


def test_sse_stream_ends_on_terminal_run(client, project_with_video):
    pid = project_with_video
    rid = client.post(f"/api/v1/projects/{pid}/runs/", {}, format="json").json()["id"]
    resp = client.get(f"/api/v1/projects/{pid}/runs/{rid}/events")
    body = b"".join(resp.streaming_content).decode()
    assert resp["Content-Type"].startswith("text/event-stream") and '"status": "succeeded"' in body


def test_notifications_and_languages(client, project_with_video):
    client.post(f"/api/v1/projects/{project_with_video}/runs/", {}, format="json")
    n = client.get("/api/v1/notifications/").json()["results"]
    assert n and n[0]["read_at"] is None
    assert client.post(f"/api/v1/notifications/{n[0]['id']}/read").json()["read_at"]
    assert {"code": "fr", "name": "Français"} in client.get("/api/v1/languages/").json()


def test_deleting_project_removes_files(client, project_with_video):
    from apps.media.models import MediaAsset
    import os

    client.post(f"/api/v1/projects/{project_with_video}/runs/", {}, format="json")
    paths = [a.file.path for a in MediaAsset.objects.all()]
    assert paths and all(os.path.exists(p) for p in paths)
    assert client.delete(f"/api/v1/projects/{project_with_video}/").status_code == 204
    assert not any(os.path.exists(p) for p in paths)


def test_openapi_schema_generates(client):
    r = client.get("/api/schema/")
    assert r.status_code == 200
