from __future__ import annotations

import pytest

from loop_ai.browser import BrowserSafetyError, BrowserSession


def _session_with_page(page=None) -> BrowserSession:
    session = object.__new__(BrowserSession)
    session.max_actions = 2
    session._actions = 0
    session._page = page
    return session


def test_browser_rejects_non_http_navigation() -> None:
    session = _session_with_page()
    with pytest.raises(BrowserSafetyError, match="HTTP"):
        session.navigate("file:///C:/Windows/win.ini")


def test_browser_blocks_transactional_clicks() -> None:
    session = _session_with_page()
    with pytest.raises(BrowserSafetyError, match="transactional"):
        session.click("Purchase now")


def test_browser_action_budget_is_enforced() -> None:
    session = _session_with_page()
    session._actions = 2
    with pytest.raises(BrowserSafetyError, match="budget"):
        session._consume()


def test_browser_rejects_localhost_destination() -> None:
    session = _session_with_page()
    with pytest.raises(BrowserSafetyError, match="private-network"):
        session.navigate("http://127.0.0.1:8000")


def test_browser_rejects_local_hostname() -> None:
    session = _session_with_page()
    with pytest.raises(BrowserSafetyError, match="private-network"):
        session.navigate("http://localhost/")
