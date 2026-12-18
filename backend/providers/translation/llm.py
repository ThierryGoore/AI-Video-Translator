import json
import re

from django.conf import settings

from core.exceptions import PermanentError, TransientError
from providers.http import post_json
from providers.translation.languages import LANG_NAMES

SYSTEM = (
    "You are a professional dubbing translator. Translate each numbered line from the source "
    "language to the target language so it sounds natural when spoken aloud. Keep meaning and "
    "register, keep proper nouns, and respect each line's max_chars limit when given. "
    "Return ONLY a JSON array of strings, one per input line, in order, with no other text."
)


class AnthropicTranslationProvider:
    """Context-aware, length-aware translation through the Anthropic Messages API."""

    name = "anthropic-llm"

    def translate(self, texts, source_lang, target_lang, context=(), max_chars=None):
        if not settings.ANTHROPIC_API_KEY:
            raise PermanentError("ANTHROPIC_API_KEY is not configured")
        lines = []
        for i, text in enumerate(texts):
            item = {"id": i, "text": text}
            if max_chars and max_chars[i]:
                item["max_chars"] = max_chars[i]
            lines.append(item)
        user = (
            f"Source language: {LANG_NAMES.get(source_lang, source_lang)}\n"
            f"Target language: {LANG_NAMES.get(target_lang, target_lang)}\n"
            + (f"Preceding lines for context (do not translate): {json.dumps(list(context), ensure_ascii=False)}\n" if context else "")
            + f"Lines:\n{json.dumps(lines, ensure_ascii=False)}"
        )
        resp = post_json(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.TRANSLATION_LLM_MODEL,
                "max_tokens": 4096,
                "system": SYSTEM,
                "messages": [{"role": "user", "content": user}],
            },
        )
        text = "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text")
        return self._parse(text, len(texts))

    @staticmethod
    def _parse(text: str, expected: int) -> list:
        match = re.search(r"\[.*\]", text, re.S)
        if not match:
            raise TransientError("LLM response did not contain a JSON array")
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise TransientError("LLM returned invalid JSON") from exc
        if not isinstance(data, list) or len(data) != expected or not all(isinstance(x, str) for x in data):
            raise TransientError("LLM returned a malformed or mis-sized translation list")
        return data
