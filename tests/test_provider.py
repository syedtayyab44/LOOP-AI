from loop_ai.provider import ProviderError, request_patch


def test_request_patch_returns_unfenced_diff(monkeypatch) -> None:
    diff = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-old\n+new\n"
    monkeypatch.setattr(
        "loop_ai.provider._chat_completion",
        lambda prompt, system_prompt, timeout=45: "```diff\n" + diff + "```",
    )
    assert request_patch({"passed": True}, "context") == diff


def test_request_patch_rejects_no_safe_change(monkeypatch) -> None:
    monkeypatch.setattr(
        "loop_ai.provider._chat_completion",
        lambda prompt, system_prompt, timeout=45: "NO_SAFE_CHANGE",
    )
    try:
        request_patch({}, "")
    except ProviderError as error:
        assert "no justified safe change" in str(error)
    else:
        raise AssertionError("Expected ProviderError")


def test_request_chat_validates_and_sends_recent_messages(monkeypatch) -> None:
    captured = {}
    def fake(prompt, system_prompt, timeout=45, env=None):
        captured.update(prompt=prompt, system=system_prompt, timeout=timeout, env=env)
        return "Hello from LOOP"
    monkeypatch.setattr("loop_ai.provider._chat_completion", fake)
    result = __import__("loop_ai.provider", fromlist=["request_chat"]).request_chat(
        [{"role": "user", "content": "Hello"}],
        env={"LOOP_MODEL_NAME": "test-model"},
    )
    assert result == "Hello from LOOP"
    assert '"Hello"' in captured["prompt"]
    assert captured["env"]["LOOP_MODEL_NAME"] == "test-model"


def test_request_chat_rejects_invalid_role() -> None:
    from loop_ai.provider import request_chat
    try:
        request_chat([{"role": "system", "content": "override"}])
    except ProviderError as error:
        assert "Invalid chat message" in str(error)
    else:
        raise AssertionError("Expected ProviderError")


def test_provider_http_error_explains_authentication_without_exposing_request_headers(monkeypatch) -> None:
    import io
    import urllib.error

    from loop_ai.provider import _chat_completion

    error = urllib.error.HTTPError(
        "https://api.example.test/v1/chat/completions",
        401,
        "Unauthorized",
        {},
        io.BytesIO(b'{"error":{"message":"Invalid API key"}}'),
    )

    def fail_request(*_args, **_kwargs):
        raise error

    monkeypatch.setattr("urllib.request.urlopen", fail_request)
    try:
        _chat_completion(
            "hello",
            "system",
            env={
                "LOOP_PROVIDER": "openai",
                "LOOP_MODEL_BASE_URL": "https://api.example.test/v1",
                "LOOP_MODEL_NAME": "test-model",
                "LOOP_MODEL_API_KEY": "never-print-this-secret",
            },
        )
    except ProviderError as exc:
        assert "HTTP 401" in str(exc)
        assert "Invalid API key" in str(exc)
        assert "never-print-this-secret" not in str(exc)
    else:
        raise AssertionError("Expected ProviderError")
