from __future__ import annotations

import platform
from typing import Any


class DesktopControlError(RuntimeError):
    pass


SAFE_ACTIONS = {"screenshot", "move", "click", "scroll", "hotkey", "type_text"}


class WindowsDesktop:
    """Opt-in visible UI automation. No shell, file, credential, or process APIs."""

    def __init__(self, *, enabled: bool = False, approval=None) -> None:
        if platform.system() != "Windows":
            raise DesktopControlError("Desktop control is supported only on Windows.")
        if not enabled:
            raise DesktopControlError("Desktop control is disabled. Enable it explicitly in settings.")
        try:
            import pyautogui
        except ImportError as exc:
            raise DesktopControlError("Install the optional desktop-control dependency.") from exc
        self._gui = pyautogui
        self._gui.FAILSAFE = True
        self._gui.PAUSE = 0.15
        self._approval = approval or (lambda _action, _args: False)

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        if action not in SAFE_ACTIONS:
            raise DesktopControlError("Unsupported desktop action.")
        if not self._approval(action, args):
            raise DesktopControlError("Action was not approved by the user.")
        if action == "screenshot":
            image = self._gui.screenshot()
            return {"action": action, "size": list(image.size), "image": image}
        if action == "move":
            x, y = int(args["x"]), int(args["y"])
            self._gui.moveTo(x, y, duration=0.2)
        elif action == "click":
            x, y = int(args["x"]), int(args["y"])
            self._gui.click(x=x, y=y, clicks=1)
        elif action == "scroll":
            amount = max(-5, min(5, int(args["amount"])))
            self._gui.scroll(amount)
        elif action == "hotkey":
            keys = args.get("keys")
            if not isinstance(keys, list) or not 1 <= len(keys) <= 3:
                raise DesktopControlError("hotkey accepts one to three keys.")
            forbidden = {"win", "command", "ctrl+alt+delete", "alt+f4"}
            if "+".join(str(k).casefold() for k in keys) in forbidden:
                raise DesktopControlError("System/destructive hotkey blocked.")
            self._gui.hotkey(*[str(k) for k in keys])
        elif action == "type_text":
            value = str(args.get("text", ""))
            if not value or len(value) > 500:
                raise DesktopControlError("Text must contain 1-500 characters.")
            self._gui.write(value, interval=0.02)
        return {"action": action, "completed": True}
