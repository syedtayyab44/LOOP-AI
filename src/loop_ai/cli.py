from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from loop_ai import __version__
from loop_ai.agent import AgentError, run_browser_task
from loop_ai.audit import run_audit
from loop_ai.hardware import hardware_snapshot, recommended_profile
from loop_ai.improve import ImprovementError, run_improvement
from loop_ai.provider import ProviderError, request_review\nfrom loop_ai.project import ProjectBuildError, build_project


def main() -> None:
    parser = argparse.ArgumentParser(prog="loop", description="LOOP AI ENGINE")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    commands.add_parser("app", help="Launch the LOOP AI desktop workspace")
    commands.add_parser("hardware", help="Show detected hardware and a safe execution profile")
    commands.add_parser("audit")
    run_parser = commands.add_parser("run")
    run_parser.add_argument("--iterations", type=int, default=1)
    improve_parser = commands.add_parser(
        "improve", help="Generate and verify bounded AI improvement proposals in an isolated worktree"
    )
    improve_parser.add_argument("--iterations", type=int, default=1)
    build_parser = commands.add_parser("build", help="Generate a new project in an isolated empty directory")\n    build_parser.add_argument("--prompt", required=True, help="Describe the project to create")\n    build_parser.add_argument("--output", default="loop-project", help="New or empty output directory")\n    commands.add_parser("review")
    agent_parser = commands.add_parser("agent", help="Run a bounded user-directed browser task")
    agent_parser.add_argument("--task", required=True, help="Natural-language task for the browser agent")
    agent_parser.add_argument("--steps", type=int, default=4)
    args = parser.parse_args()
    if args.command == "app":
        from loop_ai.desktop import main as desktop_main
        desktop_main()
        return

    project = Path.cwd()

    if args.command == "doctor":
        print(f"LOOP AI ENGINE {__version__}")
        print(f"Python: {sys.version.split()[0]}")
        for tool in ("git", "pytest", "ruff"):
            print(f"{tool}: {'available' if shutil.which(tool) else 'not found'}")
        return

    if args.command == "hardware":
        snapshot = hardware_snapshot(project)
        snapshot["recommended_profile"] = recommended_profile(snapshot)
        print(json.dumps(snapshot, indent=2))
        return

    if args.command == "audit":
        report = run_audit(project)
        print(json.dumps(report, indent=2))
        raise SystemExit(0 if report["passed"] else 1)

    if args.command == "run":
        if not 1 <= args.iterations <= 5:
            parser.error("--iterations must be between 1 and 5")
        success = True
        for index in range(args.iterations):
            print(f"LOOP cycle {index + 1}/{args.iterations}")
            report = run_audit(project)
            print(f"Audit: {'PASS' if report['passed'] else 'FAIL'}")
            print(f"Report: {report['report_path']}")
            success = success and report["passed"]
            if not report["passed"]:
                break
        raise SystemExit(0 if success else 1)

    if args.command == "improve":
        try:
            report = run_improvement(project, iterations=args.iterations)
        except (ImprovementError, ProviderError) as exc:
            print(f"Improvement stopped safely: {exc}", file=sys.stderr)
            raise SystemExit(2) from exc
        print(json.dumps(report, indent=2))
        return

    if args.command == "agent":
        try:
            result = run_browser_task(args.task, max_steps=args.steps)
        except (AgentError, ProviderError, RuntimeError, ValueError) as exc:
            print(f"Agent stopped safely: {exc}", file=sys.stderr)
            raise SystemExit(2) from exc
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["completed"] else 1)

    if args.command == "build":\n        try:\n            report = build_project(args.prompt, Path(args.output))\n        except (ProjectBuildError, ProviderError) as exc:\n            print(f"Project build stopped safely: {exc}", file=sys.stderr)\n            raise SystemExit(2) from exc\n        print(json.dumps(report, indent=2))\n        return\n\n    if args.command == "review":
        reports = sorted((project / ".loop" / "reports").glob("audit-*.json"))
        if not reports:
            print("No audit report found. Run 'loop audit' first.", file=sys.stderr)
            raise SystemExit(2)
        report = json.loads(reports[-1].read_text(encoding="utf-8"))
        try:
            review = request_review(report)
        except ProviderError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(2) from exc
        output = reports[-1].with_suffix(".review.md")
        output.write_text(review, encoding="utf-8")
        print(f"Review saved: {output}")
