from __future__ import annotations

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


def _validate_path(raw: str) -> tuple[str | None, str | None]:
    if raw in {"/dev/null", "dev/null"}:
        return None, None
    if "\\" in raw or ":" in raw or raw.startswith(("~", "//")):
        return None, f"Unsafe path syntax: {raw}"
    if raw.startswith(("a/", "b/")):
        raw = raw[2:]
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts or not path.parts or raw in {"", "."}:
        return None, f"Unsafe path: {raw}"
    normalized = path.as_posix()
    lowered = normalized.lower()
    if lowered == ".git" or lowered.startswith(".git/"):
        return None, "Git metadata cannot be modified."
    if lowered.startswith(".github/workflows/"):
        return None, "Workflow files are protected."
    if lowered in {"src/loop_ai/safety.py", "src/loop_ai/policy.py"}:
        return None, f"Protected project control: {normalized}"
    basename = path.name.lower()
    if basename.startswith(".env") and basename != ".env.example":
        return None, "Environment files are protected."
    if any(word in basename for word in ("credential", "secret", "password", "token")):
        return None, "Potential secret-bearing files are protected."
    if basename in {"id_rsa", "id_ed25519", "authorized_keys"}:
        return None, "SSH credential files are protected."
    if lowered.endswith((".pem", ".key", ".p12", ".pfx")):
        return None, "Credential or private-key files are protected."
    return normalized, None


def validate_patch(diff: str) -> PatchDecision:
    """Validate a proposed unified diff without applying or executing it."""
    if not isinstance(diff, str) or not diff.strip():
        return PatchDecision(False, "Patch is empty.")
    if len(diff.encode("utf-8")) > MAX_PATCH_BYTES:
        return PatchDecision(False, f"Patch exceeds {MAX_PATCH_BYTES} bytes.")
    if "\x00" in diff or "GIT binary patch" in diff:
        return PatchDecision(False, "Binary/NUL content is not accepted.")
    if "new file mode 120000" in diff or "old mode 120000" in diff:
        return PatchDecision(False, "Symbolic-link changes are not accepted.")

    paths: list[str] = []
    for line in diff.splitlines():
        if not (line.startswith("+++ ") or line.startswith("--- ")):
            continue
        raw = line[4:].split("\t", 1)[0]
        normalized, error = _validate_path(raw)
        if error:
            return PatchDecision(False, error)
        if normalized:
            paths.append(normalized)

    unique_paths = tuple(dict.fromkeys(paths))
    if not unique_paths:
        return PatchDecision(False, "No unified-diff file paths were found.")
    if len(unique_paths) > MAX_PATCH_FILES:
        return PatchDecision(False, f"Patch touches more than {MAX_PATCH_FILES} files.")
    return PatchDecision(
        True,
        "Patch passed static safety checks; human review is still required.",
        unique_paths,
    )
