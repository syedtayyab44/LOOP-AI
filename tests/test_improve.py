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
