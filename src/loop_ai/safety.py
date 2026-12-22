from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath


MAX_PATCH_BYTES = 64_000
MAX_PATCH_FILES = 20
PROTECTED_PATHS = (
    ".github/workflows/",
    "src/loop_ai/safety.py",
    "src/loop_ai/policy.py",
)


@dataclass(frozen=True)
class PatchDecision:
    accepted: bool
    reason: str
    files: tuple[str, ...] = ()


def validate_patch(diff: str) -> PatchDecision:
    """Validate a proposed unified diff without applying or executing it."""
    if not isinstance(diff, str) or not diff.strip():
        return PatchDecision(False, "Patch is empty.")
    if len(diff.encode("utf-8")) > MAX_PATCH_BYTES:
        return PatchDecision(False, f"Patch exceeds {MAX_PATCH_BYTES} bytes.")
    if "\x00" in diff:
        return PatchDecision(False, "Binary/NUL content is not accepted.")

    paths: list[str] = []
    for line in diff.splitlines():
        if not (line.startswith("+++ ") or line.startswith("--- ")):
            continue
        raw = line[4:].split("\t", 1)[0]
        if raw == "/dev/null":
            continue
        if raw.startswith(("a/", "b/")):
            raw = raw[2:]
        path = PurePosixPath(raw)
        if path.is_absolute() or ".." in path.parts or not path.parts:
            return PatchDecision(False, f"Unsafe path: {raw}")
        normalized = path.as_posix()
        if normalized.startswith(".git/"):
            return PatchDecision(False, "Git metadata cannot be modified.")
        if normalized.lower().endswith((".pem", ".key", ".p12", ".pfx")):
            return PatchDecision(False, "Credential or private-key files are protected.")
        if any(normalized.startswith(prefix) for prefix in PROTECTED_PATHS):
            return PatchDecision(False, f"Protected project control: {normalized}")
        paths.append(normalized)

    unique_paths = tuple(dict.fromkeys(paths))
    if not unique_paths:
        return PatchDecision(False, "No unified-diff file paths were found.")
    if len(unique_paths) > MAX_PATCH_FILES:
        return PatchDecision(False, f"Patch touches more than {MAX_PATCH_FILES} files.")
    return PatchDecision(True, "Patch passed static safety checks; human review is still required.", unique_paths)
