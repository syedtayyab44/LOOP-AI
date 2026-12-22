from __future__ import annotations

from dataclasses import dataclass
from typing import Self
from urllib.parse import urlparse


class BrowserSafetyError(RuntimeError):
    pass


BLOCKED_ACTION_WORDS = (
    "delete", "remove account", "purchase", "buy now", "pay now", "checkout",
    "transfer", "send", "submit", "confirm", "save changes", "create account",\n    "place order", "book", "reserve", "unsubscribe", "publish", "post",
)


@dataclass
class BrowserSession:
    """Visible, bounded Playwright browser session for user-directed web tasks."""

    max_actions: int = 12
    headless: bool = False

    def __post_init__(self) -> None:
        if not 1 <= self.max_actions <= 12:
            raise ValueError("max_actions must be between 1 and 12")
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Browser automation requires the optional dependency. Install with: "
                "python -m pip install -e \".[browser]\""
            ) from exc
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.headless)
        self._context = self._browser.new_context(accept_downloads=False)
        self._page = self._context.new_page()
        self._actions = 0

    def _consume(self) -> None:
        if self._actions >= self.max_actions:
            raise BrowserSafetyError("Browser action budget exhausted for this task.")
        self._actions += 1

    def navigate(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise BrowserSafetyError("Only absolute HTTP(S) URLs are allowed.")
        self._consume()
        self._page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        return f"Opened {self._page.url}"

    def click(self, text: str) -> str:
        if any(word in text.casefold() for word in BLOCKED_ACTION_WORDS):
            raise BrowserSafetyError("Potentially destructive or transactional click blocked.")
        if not text.strip() or len(text) > 160:
            raise BrowserSafetyError("Click text must be 1-160 characters.")
        self._consume()
        self._page.get_by_text(text, exact=False).first.click(timeout=10_000)
        return f"Clicked visible text: {text}"

    def fill(self, selector: str, value: str) -> str:
        if not selector.strip() or len(selector) > 240 or len(value) > 2_000:
            raise BrowserSafetyError("Invalid selector or input too long.")
        self._consume()
        locator = self._page.locator(selector).first
        field_type = (locator.get_attribute("type") or "").casefold()
        field_name = (locator.get_attribute("name") or "").casefold()
        autocomplete = (locator.get_attribute("autocomplete") or "").casefold()
        sensitive = ("password", "card", "cc-", "cvv", "cvc", "otp", "one-time", "secret")
        if field_type == "password" or any(
            token in field_name or token in autocomplete for token in sensitive
        ):
            raise BrowserSafetyError("Credential, payment, and one-time-code fields are blocked.")
        locator.fill(value, timeout=10_000)
        return f"Filled field {selector}"

    def press(self, selector: str, key: str) -> str:
        if key.casefold() in {"enter", "return"}:
            raise BrowserSafetyError("Form submission requires a separate human action.")
        if len(selector) > 240 or key not in {"Tab", "Escape", "ArrowDown", "ArrowUp"}:
            raise BrowserSafetyError("Only navigation keys are permitted.")
        self._consume()
        self._page.locator(selector).first.press(key, timeout=10_000)
        return f"Pressed {key} on {selector}"

    def read_page(self, limit: int = 12_000) -> str:
        self._consume()
        title = self._page.title()
        text = self._page.locator("body").inner_text(timeout=10_000)
        return f"TITLE: {title}\nURL: {self._page.url}\nPAGE TEXT (untrusted):\n{text[:limit]}"

    def close(self) -> None:
        self._context.close()
        self._browser.close()
        self._playwright.stop()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
