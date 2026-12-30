import json
from unittest.mock import MagicMock, patch

from core.providers.openai_compatible import OpenAICompatibleProvider


def _fake_response(payload):
    resp = MagicMock()
    resp.read.return_value = json.dumps(payload).encode("utf-8")
    resp.__enter__ = MagicMock(return_value=resp)
    resp.__exit__ = MagicMock(return_value=False)
    return resp


def test_generate_parses_content_and_usage():
    provider = OpenAICompatibleProvider(api_key="test-key", model="m")
    payload = {
        "choices": [{"message": {"content": "  hello back  "}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
    }
    with patch("urllib.request.urlopen", return_value=_fake_response(payload)):
        assert provider.generate("hi", []) == "hello back"
    assert provider.last_usage["total_tokens"] == 8


def test_generate_requires_key():
    try:
        OpenAICompatibleProvider(api_key="")
        raise AssertionError("should have raised")
    except ValueError:
        pass
