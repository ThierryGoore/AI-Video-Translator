import json
import subprocess
from pathlib import Path

from django.conf import settings

from core.exceptions import PermanentError
from providers.base import Voice


class PiperTTSProvider:
    """Local, offline TTS through the Piper CLI. Voices = *.onnx files in PIPER_VOICES_DIR."""

    name = "piper"

    def _catalog(self):
        root = Path(settings.PIPER_VOICES_DIR)
        voices = []
        if not root.is_dir():
            return voices
        for model in sorted(root.glob("*.onnx")):
            meta_file = model.with_suffix(".onnx.json")
            try:
                code = json.loads(meta_file.read_text())["language"]["code"]  # e.g. fr_FR
            except (OSError, KeyError, ValueError):
                continue
            voices.append(Voice(model.stem, code.split("_")[0].lower(), model.stem))
        return voices

    def list_voices(self, language):
        return [v for v in self._catalog() if v.language == language]

    def synthesize(self, text, voice_id, language, out_path):
        model = Path(settings.PIPER_VOICES_DIR) / f"{voice_id}.onnx"
        if not model.exists():
            raise PermanentError(f"Piper voice not found: {voice_id}")
        try:
            subprocess.run(
                [settings.PIPER_BIN, "--model", str(model), "--output_file", out_path],
                input=text.encode(), check=True, capture_output=True, timeout=300,
            )
        except FileNotFoundError as exc:
            raise PermanentError(f"Piper binary not found: {settings.PIPER_BIN}") from exc
        except subprocess.CalledProcessError as exc:
            raise PermanentError(f"Piper failed: {exc.stderr.decode(errors='ignore')[:300]}") from exc
