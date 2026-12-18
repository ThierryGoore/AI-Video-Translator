import requests

from core.exceptions import PermanentError, TransientError


def post_json(url, *, headers, json=None, data=None, timeout=120):
    """POST and map HTTP failures to transient / permanent pipeline errors."""
    try:
        resp = requests.post(url, headers=headers, json=json, data=data, timeout=timeout)
    except (requests.ConnectionError, requests.Timeout) as exc:
        raise TransientError(f"Network error calling {url}: {exc}") from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        raise TransientError(f"Provider returned HTTP {resp.status_code}")
    if resp.status_code >= 400:
        raise PermanentError(f"Provider returned HTTP {resp.status_code}: {resp.text[:300]}")
    return resp
