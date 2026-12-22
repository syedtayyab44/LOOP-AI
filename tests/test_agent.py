from __future__ import annotations

import json

import pytest

from loop_ai.agent import AgentError, _parse_plan
from loop_ai.browser import BLOCKED_ACTION_WORDS, BrowserSafetyError


def test_plan_requires_json_object_and_action_list() -> None:
    with pytest.raises(AgentError):
        _parse_plan("not json")
    with pytest.raises(AgentError):
        _parse_plan(json.dumps({"actions": "navigate"}))


def test_plan_rejects_large_action_batch() -> None:
    with pytest.raises(AgentError, match="three-action"):
        _parse_plan(json.dumps({"actions": [{"tool": "browser.read_page"}] * 4}))


def test_plan_accepts_supported_shape() -> None:
    plan = _parse_plan(json.dumps({
        "actions": [{"tool": "browser.navigate", "args": {"url": "https://example.com"}}],
        "done": False,
        "summary": "Open a page",
    }))
    assert plan["actions"][0]["tool"] == "browser.navigate"


def test_blocked_actions_include_transactional_and_destructive_words() -> None:
    assert "purchase" in BLOCKED_ACTION_WORDS
    assert "delete" in BLOCKED_ACTION_WORDS
