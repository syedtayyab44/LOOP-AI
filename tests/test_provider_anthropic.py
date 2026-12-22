from __future__ import annotations

import json

from loop_ai.provider import _chat_completion


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def test_anthropic_messages_api_uses_native_headers_and_response(monkeypatch) -> None:
    import urllib.request

    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = request.headers
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse({"content": [{"type": "text", "text": "{\"actions\":[]}"}]})

    monkeypatch.setenv("LOOP_PROVIDER", "anthropic")
    monkeypatch.setenv("LOOP_MODEL_NAME", "claude-test")
    monkeypatch.setenv("LOOP_MODEL_API_KEY", "test-key")
    monkeypatch.delenv("LOOP_MODEL_BASE_URL", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    result = _chat_completion("do task", "system rules")

    assert result == '{"actions":[]}'
    assert captured["url"] == "https://api.anthropic.com/v1/messages"
    assert captured["headers"]["X-api-key"] == "test-key"
    assert captured["headers"]["Anthropic-version"] == "2023-06-01"
    assert captured["body"]["system"] == "system rules"
    assert captured["body"]["model"] == "claude-test"
