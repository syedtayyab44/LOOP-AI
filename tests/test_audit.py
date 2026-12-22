from pathlib import Path

from loop_ai.audit import run_audit


def test_audit_writes_report(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    report = run_audit(tmp_path)
    assert "passed" in report
    assert Path(report["report_path"]).exists()
    assert len(report["checks"]) == 2


def test_audit_contains_check_names(tmp_path: Path) -> None:
    report = run_audit(tmp_path)
    assert [item["name"] for item in report["checks"]] == ["pytest", "ruff"]
