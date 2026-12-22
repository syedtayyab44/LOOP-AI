from loop_ai.safety import validate_patch


def test_accepts_small_normal_patch() -> None:
    diff = "--- a/src/example.py\n+++ b/src/example.py\n@@ -1 +1 @@\n-old\n+new\n"
    decision = validate_patch(diff)
    assert decision.accepted
    assert decision.files == ("src/example.py",)


def test_rejects_path_traversal() -> None:
    diff = "--- a/../../outside.py\n+++ b/../../outside.py\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_control_file_changes() -> None:
    diff = "--- a/src/loop_ai/safety.py\n+++ b/src/loop_ai/safety.py\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_private_key_files() -> None:
    diff = "--- a/deploy/private.pem\n+++ b/deploy/private.pem\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_environment_files() -> None:
    diff = "--- a/.env\n+++ b/.env\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_workflow_changes() -> None:
    diff = "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_windows_path_syntax() -> None:
    diff = "--- a/C:\\temp\\bad.py\n+++ b/C:\\temp\\bad.py\n@@ -1 +1 @@\n-a\n+b\n"
    assert not validate_patch(diff).accepted


def test_rejects_symlink_changes() -> None:
    diff = "diff --git a/link b/link\nnew file mode 120000\n--- /dev/null\n+++ b/link\n@@ -0,0 +1 @@\n+target\n"
    assert not validate_patch(diff).accepted


def test_rejects_empty_diff() -> None:
    assert not validate_patch("").accepted
