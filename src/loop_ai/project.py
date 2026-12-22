from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path, PurePosixPath

from loop_ai.provider import ProviderError, request_project_spec

MAX_FILES = 40
MAX_FILE_BYTES = 128_000
MAX_TOTAL_BYTES = 1_000_000
BLOCKED_NAMES = {".env", ".env.local", "id_rsa", "id_ed25519", "authorized_keys"}
BLOCKED_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


class ProjectBuildError(RuntimeError):
    pass


def _safe_relative_path(raw: object) -> str:
    if not isinstance(raw, str) or not raw or len(raw) > 240:
        raise ProjectBuildError("Every generated file needs a valid relative path.")
    if "\\" in raw or ":" in raw or raw.startswith(("/", "~")):
        raise ProjectBuildError(f"Unsafe project path: {raw!r}")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ProjectBuildError(f"Unsafe project path: {raw!r}")
    normalized = path.as_posix()
    name = path.name.lower()
    if name in BLOCKED_NAMES or name.startswith(".env.") or name.endswith(tuple(BLOCKED_SUFFIXES)):
        raise ProjectBuildError(f"Generated credential file is blocked: {normalized}")
    if any(word in name for word in ("credential", "secret", "password", "token")):
        raise ProjectBuildError(f"Potential secret-bearing file is blocked: {normalized}")
    if normalized == ".git" or normalized.startswith(".git/"):
        raise ProjectBuildError("Git metadata cannot be generated.")
    return normalized


def validate_project_spec(payload: object) -> dict[str, str]:
    if not isinstance(payload, dict) or not isinstance(payload.get("files"), list):
        raise ProjectBuildError("Model response must be an object containing a files array.")
    files = payload["files"]
    if not 1 <= len(files) <= MAX_FILES:
        raise ProjectBuildError(f"Project must contain 1-{MAX_FILES} files.")
    result: dict[str, str] = {}
    total = 0
    for item in files:
        if not isinstance(item, dict):
            raise ProjectBuildError("Each file entry must be an object.")
        path = _safe_relative_path(item.get("path"))
        content = item.get("content")
        if not isinstance(content, str):
            raise ProjectBuildError(f"File content must be text: {path}")
        size = len(content.encode("utf-8"))
        if size > MAX_FILE_BYTES:
            raise ProjectBuildError(f"File exceeds {MAX_FILE_BYTES} bytes: {path}")
        if path in result:
            raise ProjectBuildError(f"Duplicate generated path: {path}")
        total += size
        if total > MAX_TOTAL_BYTES:
            raise ProjectBuildError("Generated project exceeds the total size limit.")
        result[path] = content
    return result


def verify_project_files(files: dict[str, str]) -> dict[str, object]:
    """Perform non-executing syntax/format checks on generated source files."""
    errors: list[dict[str, str]] = []
    checked = 0
    for path, content in files.items():
        suffix = PurePosixPath(path).suffix.lower()
        try:
            if suffix == ".py":
                ast.parse(content, filename=path)
                checked += 1
            elif PurePosixPath(path).name.lower() in {"package.json", "tsconfig.json"}:
                json.loads(content)
                checked += 1
            elif PurePosixPath(path).name.lower() == "pyproject.toml":
                tomllib.loads(content)
                checked += 1
        except (SyntaxError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
            errors.append({"path": path, "error": str(exc)[:500]})
    return {"passed": not errors, "files_checked": checked, "errors": errors,
            "execution_performed": False}


def build_project(prompt: str, output: Path, env: dict[str, str] | None = None) -> dict:
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 8_000:
        raise ProjectBuildError("Project prompt must contain 1-8000 characters.")
    target = output.expanduser().resolve()
    if target.exists():
        if not target.is_dir() or any(target.iterdir()):
            raise ProjectBuildError(
                "Output directory must be new or empty; existing files are never overwritten."
            )
    try:
        raw = request_project_spec(prompt, env=env)
        payload = json.loads(raw)
        files = validate_project_spec(payload)
        verification = verify_project_files(files)
        if not verification["passed"]:
            raise ProjectBuildError(
                "Generated source failed static verification: "
                + json.dumps(verification["errors"], ensure_ascii=False)
            )
        target.mkdir(parents=True, exist_ok=True)
        for relative, content in files.items():
            destination = target.joinpath(*PurePosixPath(relative).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() or destination.is_symlink():
                raise ProjectBuildError(f"Refusing to overwrite existing path: {relative}")
            destination.write_text(content, encoding="utf-8", newline="\\n")
    except (ProviderError, json.JSONDecodeError, OSError, ValueError) as exc:
        raise ProjectBuildError(f"Project generation stopped safely: {exc}") from exc
    return {
        "created": True,
        "output": str(target),
        "file_count": len(files),
        "files": sorted(files),
        "static_verification": verification,
        "next_steps": [
            "Review the generated source before running it.",
            "Install dependencies only after reviewing package manifests and install scripts.",
            "Run the project's tests in a disposable environment.",
            "Create a separate GitHub repository only after reviewing the generated project.",
        ],
        "execution_performed": False,
        "github_repository_created": False,
    }
