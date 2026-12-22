from __future__ import annotations

import json
import urllib.error
import urllib.request


class LocalModelError(RuntimeError):
    pass


def ollama_chat(messages: list[dict[str, str]], *, model: str = "qwen2.5:7b",
                base_url: str = "http://127.0.0.1:11434", timeout: int = 180) -> str:
    """Call a local Ollama server. Requests are sent only to loopback by default."""
    if not messages or len(messages) > 32:
        raise LocalModelError("messages must contain 1-32 entries")
    if not base_url.startswith("http://127.0.0.1:") and not base_url.startswith("http://localhost:"):
        raise LocalModelError("Local inference endpoint must use localhost/127.0.0.1.")
    normalized = []
    for item in messages:
        if item.get("role") not in {"system", "user", "assistant"} or not isinstance(item.get("content"), str):
            raise LocalModelError("Invalid chat message.")
        normalized.append({"role": item["role"], "content": item["content"][:12000]})
    body = json.dumps({"model": model, "messages": normalized, "stream": False}).encode()
    request = urllib.request.Request(base_url.rstrip("/") + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        answer = payload.get("message", {}).get("content", "")
        if not isinstance(answer, str) or not answer.strip():
            raise LocalModelError("Ollama returned an empty response.")
        return answer.strip()
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
        raise LocalModelError(f"Local model request failed: {exc}") from exc
