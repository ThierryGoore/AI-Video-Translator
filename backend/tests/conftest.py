import subprocess

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from tests import fakes


@pytest.fixture(scope="session")
def video_bytes(tmp_path_factory):
    """A real 9-second H.264/AAC MP4 generated with ffmpeg."""
    path = tmp_path_factory.mktemp("vid") / "sample.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=15:duration=9",
         "-f", "lavfi", "-i", "sine=frequency=220:duration=9", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", str(path)], check=True)
    return path.read_bytes()


@pytest.fixture(autouse=True)
def reset_fakes():
    from django.core.cache import cache
    cache.clear()
    fakes.FakeTranscription.fail_with = None
    fakes.FakeTTS.fail_with = None
    fakes.FakeTranslation.calls = 0
    fakes.FakeTranslation.transient_failures = 0
    yield


@pytest.fixture
def client(transactional_db):
    c = APIClient()
    r = c.post("/api/v1/auth/register", {"email": "a@example.com", "password": "S3cure-pass-phrase"}, format="json")
    assert r.status_code == 201, r.content
    return c


@pytest.fixture
def project_with_video(client, video_bytes):
    p = client.post("/api/v1/projects/", {"title": "Demo", "target_lang": "fr"}, format="json").json()
    r = client.post(f"/api/v1/projects/{p['id']}/upload/", {"file": SimpleUploadedFile("demo.mp4", video_bytes, "video/mp4")}, format="multipart")
    assert r.status_code == 201, r.content
    return p["id"]
