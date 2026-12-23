from loop_ai.languages import detect_languages, profile_for_file


def test_profile_for_file_is_case_insensitive():
    assert profile_for_file("src/main.RS").name == "Rust"
    assert profile_for_file("app.TSX").name == "TypeScript"
    assert profile_for_file("unknown.bin") is None


def test_detect_languages_from_extensions_and_manifests(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.rs").write_text("fn main() {}")
    (tmp_path / "web.tsx").write_text("export const App = () => null")
    (tmp_path / "go.mod").write_text("module example.com/demo")
    names = [profile.name for profile in detect_languages(tmp_path)]
    assert names == ["Rust", "TypeScript", "Go"]


def test_detect_languages_ignores_build_directories(tmp_path):
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "generated.rs").write_text("fn main() {}")
    (tmp_path / "app.py").write_text("print('safe')")
    assert [p.name for p in detect_languages(tmp_path)] == ["Python"]
