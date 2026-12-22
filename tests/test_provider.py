from loop_ai.provider import ProviderError, request_patch


def test_request_patch_returns_unfenced_diff(monkeypatch) -> None:
    diff = "--- a/example.py\\n+++ b/example.py\\n@@ -1 +1 @@\\n-old\\n+new\\n"
    monkeypatch.setattr(
        "loop_ai.provider._chat_completion",
        lambda prompt, system_prompt, timeout=45: "```diff\\n" + diff + "```",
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
