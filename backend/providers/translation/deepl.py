from django.conf import settings

from core.exceptions import PermanentError
from providers.http import post_json

_TARGET = {"en": "EN-US", "pt": "PT-PT"}


class DeepLTranslationProvider:
    """DeepL adapter. DeepL cannot target a length, so `max_chars` is ignored."""

    name = "deepl"

    def translate(self, texts, source_lang, target_lang, context=(), max_chars=None):
        key = settings.DEEPL_API_KEY
        if not key:
            raise PermanentError("DEEPL_API_KEY is not configured")
        host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
        body = {
            "text": list(texts),
            "target_lang": _TARGET.get(target_lang, target_lang.upper()),
            "preserve_formatting": True,
        }
        if source_lang and source_lang != "auto":
            body["source_lang"] = source_lang.upper()
        if context:
            body["context"] = " ".join(context)[:1000]
        resp = post_json(
            f"https://{host}/v2/translate",
            headers={"Authorization": f"DeepL-Auth-Key {key}"},
            json=body,
        )
        items = resp.json().get("translations", [])
        if len(items) != len(texts):
            raise PermanentError("DeepL returned an unexpected number of translations")
        return [i["text"] for i in items]
