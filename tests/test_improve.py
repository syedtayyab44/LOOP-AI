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


def test_iteration_limit_is_bounded(tmp_path: Path) -> None:
    with pytest.raises(ImprovementError, match="between 1 and 3"):
        run_improvement(tmp_path, iterations=4)
