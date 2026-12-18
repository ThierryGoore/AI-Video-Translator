import json
import subprocess
from unittest import mock

import pytest

from core.exceptions import PermanentError, TransientError
from providers.registry import get_provider
from providers.translation.deepl import DeepLTranslationProvider
from providers.translation.llm import AnthropicTranslationProvider
from providers.tts.piper import PiperTTSProvider


class Resp:
    def __init__(self, status=200, body=None, content=b""):
        self.status_code, self._body, self.content, self.text = status, body, content, json.dumps(body)

    def json(self):
        return self._body


def test_registry_uses_settings_and_rejects_unknown_kind():
    assert get_provider("tts").name == "fake-tts"
    with pytest.raises(ValueError):
        get_provider("nope")


def test_llm_translation_parses_json_and_validates_size(settings):
    settings.ANTHROPIC_API_KEY = "k"
    body = {"content": [{"type": "text", "text": 'Voici: ["Bonjour", "Salut"]'}]}
    with mock.patch("requests.post", return_value=Resp(200, body)) as post:
        assert AnthropicTranslationProvider().translate(["Hello", "Hi"], "en", "fr", max_chars=[20, None]) == ["Bonjour", "Salut"]
        sent = post.call_args.kwargs["json"]
        assert sent["model"] == settings.TRANSLATION_LLM_MODEL and '"max_chars": 20' in sent["messages"][0]["content"]
    with mock.patch("requests.post", return_value=Resp(200, {"content": [{"type": "text", "text": '["only one"]'}]})):
        with pytest.raises(TransientError):
            AnthropicTranslationProvider().translate(["a", "b"], "en", "fr")


def test_http_error_mapping(settings):
    settings.ANTHROPIC_API_KEY = "k"
    with mock.patch("requests.post", return_value=Resp(503, {})):
        with pytest.raises(TransientError):
            AnthropicTranslationProvider().translate(["a"], "en", "fr")
    with mock.patch("requests.post", return_value=Resp(401, {"error": "bad key"})):
        with pytest.raises(PermanentError):
            AnthropicTranslationProvider().translate(["a"], "en", "fr")


def test_missing_keys_fail_permanently(settings):
    settings.ANTHROPIC_API_KEY = settings.DEEPL_API_KEY = ""
    with pytest.raises(PermanentError):
        AnthropicTranslationProvider().translate(["a"], "en", "fr")
    with pytest.raises(PermanentError):
        DeepLTranslationProvider().translate(["a"], "en", "fr")


def test_deepl_request_shape(settings):
    settings.DEEPL_API_KEY = "abc:fx"
    with mock.patch("requests.post", return_value=Resp(200, {"translations": [{"text": "Bonjour"}]})) as post:
        assert DeepLTranslationProvider().translate(["Hello"], "en", "fr") == ["Bonjour"]
        assert "api-free.deepl.com" in post.call_args.args[0]
        assert post.call_args.kwargs["json"]["target_lang"] == "FR"


def test_piper_catalog_and_synthesis(settings, tmp_path):
    (tmp_path / "fr_FR-siwis-medium.onnx").write_bytes(b"x")
    (tmp_path / "fr_FR-siwis-medium.onnx.json").write_text(json.dumps({"language": {"code": "fr_FR"}}))
    (tmp_path / "en_US-amy-medium.onnx").write_bytes(b"x")
    (tmp_path / "en_US-amy-medium.onnx.json").write_text(json.dumps({"language": {"code": "en_US"}}))
    settings.PIPER_VOICES_DIR = str(tmp_path)
    p = PiperTTSProvider()
    assert [v.voice_id for v in p.list_voices("fr")] == ["fr_FR-siwis-medium"]
    with mock.patch("subprocess.run") as run:
        p.synthesize("Bonjour", "fr_FR-siwis-medium", "fr", "/tmp/o.wav")
        assert run.call_args.args[0][:2] == [settings.PIPER_BIN, "--model"]
    with pytest.raises(PermanentError):
        p.synthesize("x", "missing", "fr", "/tmp/o.wav")
    settings.PIPER_VOICES_DIR = "/nonexistent"
    assert p.list_voices("fr") == []


def test_burned_subtitles_render(client, project_with_video):
    has_libass = b"subtitles" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True).stdout
    if not has_libass:
        pytest.skip("ffmpeg without libass")
    pid = project_with_video
    r = client.post(f"/api/v1/projects/{pid}/runs/", {"burn_subtitles": True}, format="json")
    run = client.get(f"/api/v1/projects/{pid}/runs/{r.json()['id']}/").json()
    assert run["status"] == "succeeded", run["error"]
