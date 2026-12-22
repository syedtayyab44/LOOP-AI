from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass
class CheckResult:
    name: str
    command: list[str]
    available: bool
    passed: bool
    returncode: int | None
    output: str


def _run_check(name: str, command: list[str], cwd: Path, env: dict[str, str]) -> CheckResult:
    available = shutil.which(command[0]) is not None or command[0] == sys.executable
    if not available:
        return CheckResult(name, command, False, False, None, f"{command[0]} not found")
    try:
        proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=300, check=False, env=env)
        output = (proc.stdout + "\n" + proc.stderr).strip()[-12000:]
        return CheckResult(name, command, True, proc.returncode == 0, proc.returncode, output)
    except subprocess.TimeoutExpired:
        return CheckResult(name, command, True, False, None, "Timed out after 300 seconds")


def run_audit(project: Path) -> dict:
    project = project.resolve()
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    source_path = project / "src"
    if source_path.is_dir():
        current_pythonpath = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = os.pathsep.join(
            [str(source_path), current_pythonpath] if current_pythonpath else [str(source_path)]
        )
    checks = [
        _run_check("pytest", [sys.executable, "-m", "pytest"], project, environment),
        _run_check("ruff", [sys.executable, "-m", "ruff", "check", "."], project, environment),
    ]
    report = {
        "created_at": datetime.now(UTC).isoformat(),
        "project": str(project),
        "passed": all(check.passed for check in checks),
        "checks": [asdict(check) for check in checks],
    }
    report_dir = project / ".loop" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    report_path = report_dir / f"audit-{stamp}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["report_path"] = str(report_path)
    return report
