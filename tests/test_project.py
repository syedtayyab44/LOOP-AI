import json

import pytest

from loop_ai.project import (
    ProjectBuildError,
    build_project,
    validate_project_spec,
    verify_project_files,
)


def test_validate_project_spec_accepts_normal_files():
    files = validate_project_spec({"files": [
        {"path": "src/main.py", "content": "print('hello')\\n"},
        {"path": "README.md", "content": "# Demo\\n"},
    ]})
    assert sorted(files) == ["README.md", "src/main.py"]


@pytest.mark.parametrize("path", ["../escape.txt", "/absolute.txt", ".env", "keys/private.pem", ".git/config"])
def test_validate_project_spec_rejects_unsafe_paths(path):
    with pytest.raises(ProjectBuildError):
        validate_project_spec({"files": [{"path": path, "content": "unsafe"}]})


def test_validate_project_spec_rejects_duplicate_paths():
    with pytest.raises(ProjectBuildError, match="Duplicate"):
        validate_project_spec({"files": [
            {"path": "README.md", "content": "one"},
            {"path": "README.md", "content": "two"},
        ]})


def test_build_project_never_overwrites_existing_files(tmp_path, monkeypatch):
    target = tmp_path / "project"
    target.mkdir()
    (target / "keep.txt").write_text("keep", encoding="utf-8")
    with pytest.raises(ProjectBuildError, match="never overwritten"):
        build_project("make a demo", target)
    assert (target / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_build_project_writes_and_verifies_validated_files(tmp_path, monkeypatch):
    from loop_ai import project
    monkeypatch.setattr(project, "request_project_spec", lambda prompt, env=None: json.dumps({
        "files": [
            {"path": "README.md", "content": "# Demo\\n"},
            {"path": "src/app.py", "content": "print('ok')\\n"},
            {"path": "package.json", "content": '{"scripts": {"test": "node --test"}}'},
        ]
    }))
    report = build_project("make a tiny demo", tmp_path / "new-project")
    assert report["created"] is True
    assert report["file_count"] == 3
    assert report["static_verification"]["passed"] is True
    assert report["execution_performed"] is False
    assert (tmp_path / "new-project" / "src" / "app.py").exists()


def test_static_verification_rejects_invalid_python_and_json():
    report = verify_project_files({
        "main.py": "def broken(:\\n pass",
        "package.json": "{not json}",
    })
    assert report["passed"] is False
    assert {item["path"] for item in report["errors"]} == {"main.py", "package.json"}


def test_static_verification_does_not_execute_code(tmp_path):
    marker = tmp_path / "should-not-exist"
    source = f"from pathlib import Path\\nPath({str(marker)!r}).touch()\\n"
    report = verify_project_files({"main.py": source})
    assert report["passed"] is True
    assert report["execution_performed"] is False
    assert not marker.exists()
