from pathlib import Path

import pytest

from loop_ai.improve import ImprovementError, _collect_context, run_improvement


def test_context_skips_secret_files_and_virtualenv(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / ".venv").mkdir()
    (tmp_path / "src" / "app.py").write_text("print('safe')", encoding="utf-8")
    (tmp_path / ".env").write_text("API_KEY=do-not-read", encoding="utf-8")
    (tmp_path / ".venv" / "hidden.py").write_text("secret", encoding="utf-8")
    context = _collect_context(tmp_path)
    assert "app.py" in context
    assert "do-not-read" not in context
    assert "hidden.py" not in context


def test_context_redacts_embedded_api_keys(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "settings.py").write_text(
        'api_key = "sk-example-secret-value"\n', encoding="utf-8"
    )
    context = _collect_context(tmp_path)
    assert "sk-example-secret-value" not in context
    assert "<REDACTED>" in context


def test_context_skips_symlinked_source(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-secret.py"
    outside.write_text("password = 'outside-secret-value'", encoding="utf-8")
    link = tmp_path / "linked.py"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Symlinks are unavailable in this environment.")
    assert "outside-secret-value" not in _collect_context(tmp_path)


def test_iteration_limit_is_bounded(tmp_path: Path) -> None:
    with pytest.raises(ImprovementError, match="between 1 and 3"):
        run_improvement(tmp_path, iterations=4)


def test_improvement_is_verified_in_worktree_and_exported(tmp_path: Path, monkeypatch) -> None:
    import subprocess

    project = tmp_path / "repo"
    (project / "src").mkdir(parents=True)
    (project / "tests").mkdir()
    (project / "src" / "sample.py").write_text("VALUE = 1\n", encoding="utf-8")
    sample_test = (
        "from pathlib import Path\n\n"
        "from sample import VALUE\n\n\n"
        "def test_value() -> None:\n"
        "    source = Path(__import__('sample').__file__).resolve()\n"
        "    expected = Path(__file__).resolve().parents[1] / 'src' / 'sample.py'\n"
        "    assert source == expected\n"
        "    assert VALUE == 2\n"
    )
    (project / "tests" / "test_sample.py").write_text(sample_test, encoding="utf-8")
    (project / ".gitignore").write_text(".loop/\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "config", "user.email", "loop-test@example.invalid"], cwd=project, check=True)
    subprocess.run(["git", "config", "user.name", "LOOP Test"], cwd=project, check=True)
    subprocess.run(["git", "add", "."], cwd=project, check=True)
    subprocess.run(["git", "commit", "-m", "fixture"], cwd=project, check=True)

    diff = (
        "diff --git a/src/sample.py b/src/sample.py\n"
        "--- a/src/sample.py\n"
        "+++ b/src/sample.py\n"
        "@@ -1 +1 @@\n"
        "-VALUE = 1\n"
        "+VALUE = 2\n"
    )
    monkeypatch.setattr("loop_ai.improve.request_patch", lambda audit, context: diff)
    result = run_improvement(project)

    assert result["iterations"][0]["verification_passed"] is True
    assert "VALUE = 2" in Path(project / result["verified_patch"]).read_text(encoding="utf-8")
    assert (project / "src" / "sample.py").read_text(encoding="utf-8") == "VALUE = 1\n"
