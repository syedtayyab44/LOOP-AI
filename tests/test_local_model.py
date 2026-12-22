import pytest

from loop_ai.local_model import LocalModelError, ollama_chat


def test_local_model_rejects_non_loopback_endpoint():
    with pytest.raises(LocalModelError, match="localhost"):
        ollama_chat([{"role": "user", "content": "hi"}], base_url="https://example.com")
