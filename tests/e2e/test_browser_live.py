from __future__ import annotations

import os

import pytest

from loop_ai.browser import BrowserSession


@pytest.mark.skipif(os.getenv("LOOP_RUN_BROWSER_E2E") != "1", reason="live browser E2E is CI-gated")
def test_live_browser_can_open_and_read_public_page():
    with BrowserSession(max_actions=3, headless=True) as browser:
        opened = browser.navigate("https://example.com")
        page = browser.read_page()
    assert "example.com" in opened
    assert "Example Domain" in page
