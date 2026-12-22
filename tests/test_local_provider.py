from __future__ import annotations

import json

from loop_ai import provider


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return json.dumps({"message": {"content": "local reply"}}).encode()


def test_ollama_provider_needs_no_api_key(monkeypatch):
    monkeypatch.setattr(provider.urllib.request, "urlopen", lambda *_a, **_k: FakeResponse())
    result = provider._chat_completion(
        "hello", "system", env={"LOOP_PROVIDER": "ollama", "LOOP_MODEL_NAME": "qwen2.5:7b"}
    )
    assert result == "local reply"


def test_ollama_provider_rejects_remote_endpoint():
    import pytest

    with pytest.raises(provider.ProviderError, match="loopback"):
        provider._chat_completion(
            "hello", "system",
            env={"LOOP_PROVIDER": "ollama", "LOOP_MODEL_BASE_URL": "https://example.com"},
        )
