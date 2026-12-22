from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from loop_ai.audit import run_audit
from loop_ai.policy import MAX_ITERATIONS
from loop_ai.provider import request_patch
from loop_ai.safety import validate_patch

SKIP_DIRS = {".git", ".loop", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}
ALLOWED_SUFFIXES = {".py", ".toml", ".md", ".yml", ".yaml", ".json"}
SECRET_WORDS = ("secret", "credential", "token", "password", "id_rsa", "private_key")
SECRET_ASSIGNMENT = re.compile(r"(?i)(api[_-]?key|secret|password|access[_-]?token|auth[_-]?token)(\s*[=:]\s*)([^\s,;]+)")


class ImprovementError(RuntimeError):
    pass


def _git(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args], cwd=project, capture_output=True, text=True, timeout=30, check=False
    )
    if result.returncode:
        raise ImprovementError((result.stderr or result.stdout).strip() or "Git command failed.")
    return result


def _collect_context(project: Path, limit: int = 100_000) -> str:
    chunks: list[str] = []
    used = 0
    count = 0
    for root, directories, filenames in os.walk(project):
        directories[:] = sorted(name for name in directories if name not in SKIP_DIRS)
        for filename in sorted(filenames):
            path = Path(root) / filename
            if path.is_symlink() or path.suffix.lower() not in ALLOWED_SUFFIXES:
                continue
            name = path.name.lower()
            if name.startswith(".env") or any(word in name for word in SECRET_WORDS):
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            if len(content) > 20_000:
                continue
            content = SECRET_ASSIGNMENT.sub(r"\1\2<REDACTED>", content)
            block = f"\n--- FILE: {path.relative_to(project).as_posix()} ---\n{content}\n"
            if used + len(block) > limit or count >= 40:
                return "".join(chunks)
            chunks.append(block)
            used += len(block)
            count += 1
    return "".join(chunks)


def _clear_bytecode_caches(project: Path) -> None:
    for root, directories, _ in os.walk(project):
        if "__pycache__" in directories:
            shutil.rmtree(Path(root) / "__pycache__", ignore_errors=True)
            directories.remove("__pycache__")
        directories[:] = [name for name in directories if name not in SKIP_DIRS]


def _audit_summary(report: dict) -> dict:
    return {
        "passed": report["passed"],
        "checks": [
            {
                "name": check["name"],
                "passed": check["passed"],
                "returncode": check["returncode"],
                "output": check["output"],
            }
            for check in report["checks"]
        ],
    }


def run_improvement(
    project: Path, iterations: int = 1, env: dict[str, str] | None = None
) -> dict:
    project = project.resolve()
    if not 1 <= iterations <= min(3, MAX_ITERATIONS):
        raise ImprovementError("Improvement iterations must be between 1 and 3.")

    _git(project, "rev-parse", "--is-inside-work-tree")
    status = _git(project, "status", "--porcelain").stdout.strip()
    if status:
        raise ImprovementError(
            "Working tree is not clean. Commit or stash source changes before running LOOP improve."
        )
    base_sha = _git(project, "rev-parse", "HEAD").stdout.strip()
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%SZ")
    proposal_dir = project / ".loop" / "proposals"
    proposal_dir.mkdir(parents=True, exist_ok=True)
    iteration_results: list[dict] = []
    final_diff = ""

    with tempfile.TemporaryDirectory(prefix="loop-ai-worktree-") as temporary:
        worktree = Path(temporary) / "workspace"
        _git(project, "worktree", "add", "--detach", str(worktree), base_sha)
        try:
            for number in range(1, iterations + 1):
                audit = run_audit(worktree)
                context = _collect_context(worktree)
                diff = request_patch(audit, context, env=env) if env is not None else request_patch(audit, context)
                decision = validate_patch(diff)
                if not decision.accepted:
                    iteration_results.append({
                        "iteration": number, "accepted": False, "reason": decision.reason
                    })
                    break

                check = subprocess.run(
                    ["git", "apply", "--check", "-"], cwd=worktree, input=diff,
                    capture_output=True, text=True, timeout=30, check=False,
                )
                if check.returncode:
                    iteration_results.append({
                        "iteration": number, "accepted": False,
                        "reason": (check.stderr or check.stdout).strip() or "git apply --check failed",
                    })
                    break

                applied = subprocess.run(
                    ["git", "apply", "--"], cwd=worktree, input=diff,
                    capture_output=True, text=True, timeout=30, check=False,
                )
                if applied.returncode:
                    iteration_results.append({
                        "iteration": number, "accepted": False,
                        "reason": (applied.stderr or applied.stdout).strip() or "git apply failed",
                    })
                    break

                _clear_bytecode_caches(worktree)
                verification = run_audit(worktree)
                if not verification["passed"]:
                    subprocess.run(
                        ["git", "apply", "--reverse", "--"], cwd=worktree, input=diff,
                        capture_output=True, text=True, timeout=30, check=False,
                    )
                    iteration_results.append({
                        "iteration": number, "accepted": False,
                        "reason": "Candidate failed verification; it was reverted in the disposable worktree.",
                        "verification": _audit_summary(verification),
                    })
                    break

                iteration_results.append({
                    "iteration": number, "accepted": True,
                    "files": list(decision.files), "verification_passed": True,
                    "verification": _audit_summary(verification),
                })
            final_diff = _git(worktree, "diff", base_sha).stdout
        finally:
            subprocess.run(
                ["git", "worktree", "remove", "--force", str(worktree)],
                cwd=project, capture_output=True, text=True, timeout=30, check=False,
            )
            subprocess.run(
                ["git", "worktree", "prune"], cwd=project,
                capture_output=True, text=True, timeout=30, check=False,
            )

    if not final_diff.strip():
        raise ImprovementError(
            "No verified improvement was produced. Iteration details: "
            + json.dumps(iteration_results, indent=2)
        )

    patch_path = proposal_dir / f"loop-proposal-{stamp}.diff"
    report_path = proposal_dir / f"loop-proposal-{stamp}.json"
    patch_path.write_text(final_diff, encoding="utf-8")
    report = {
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "base_commit": base_sha,
        "iterations_requested": iterations,
        "iterations": iteration_results,
        "verified_patch": str(patch_path.relative_to(project)),
        "applied_to_original_repository": False,
        "auto_commit": False,
        "auto_push": False,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["report_path"] = str(report_path)
    return report
