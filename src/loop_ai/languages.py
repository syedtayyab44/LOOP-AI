"""Language and toolchain metadata for safe polyglot project planning.

This module detects project languages from filenames and common manifests. It
only describes toolchains; it never executes detected commands.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LanguageProfile:
    name: str
    extensions: tuple[str, ...]
    manifests: tuple[str, ...]
    runtimes: tuple[str, ...]
    formatters: tuple[str, ...]
    linters: tuple[str, ...]
    test_tools: tuple[str, ...]


PROFILES: tuple[LanguageProfile, ...] = (
    LanguageProfile("Rust", (".rs",), ("Cargo.toml",), ("rustc", "cargo"), ("rustfmt",), ("clippy",), ("cargo test",)),
    LanguageProfile("Python", (".py", ".pyi"), ("pyproject.toml", "requirements.txt", "Pipfile"), ("python",), ("ruff format",), ("ruff", "mypy"), ("pytest", "unittest")),
    LanguageProfile("JavaScript", (".js", ".mjs", ".cjs", ".jsx"), ("package.json",), ("node", "npm"), ("prettier",), ("eslint",), ("npm test",)),
    LanguageProfile("TypeScript", (".ts", ".tsx", ".mts", ".cts"), ("tsconfig.json", "package.json"), ("node", "npm", "tsc"), ("prettier",), ("eslint", "tsc --noEmit"), ("vitest", "jest", "npm test")),
    LanguageProfile("Go", (".go",), ("go.mod",), ("go",), ("gofmt",), ("go vet",), ("go test",)),
    LanguageProfile("Java", (".java",), ("pom.xml", "build.gradle", "build.gradle.kts"), ("java", "javac"), ("google-java-format",), ("checkstyle",), ("mvn test", "gradle test")),
    LanguageProfile("Kotlin", (".kt", ".kts"), ("build.gradle.kts", "settings.gradle.kts"), ("kotlin", "kotlinc", "gradle"), ("ktlint",), ("detekt",), ("gradle test",)),
    LanguageProfile("C", (".c", ".h"), ("CMakeLists.txt", "Makefile"), ("cc", "clang", "gcc", "cmake"), ("clang-format",), ("clang-tidy",), ("ctest",)),
    LanguageProfile("C++", (".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx"), ("CMakeLists.txt", "meson.build"), ("c++", "clang++", "g++", "cmake"), ("clang-format",), ("clang-tidy",), ("ctest",)),
    LanguageProfile("C#", (".cs",), ("*.csproj", "*.sln"), ("dotnet",), ("dotnet format",), ("dotnet format",), ("dotnet test",)),
    LanguageProfile("PHP", (".php",), ("composer.json",), ("php", "composer"), ("php-cs-fixer",), ("phpstan",), ("phpunit",)),
    LanguageProfile("Ruby", (".rb",), ("Gemfile",), ("ruby", "bundle"), ("rubocop -A",), ("rubocop",), ("rspec", "rake test")),
    LanguageProfile("Swift", (".swift",), ("Package.swift",), ("swift",), ("swift-format",), ("swiftlint",), ("swift test",)),
    LanguageProfile("Dart", (".dart",), ("pubspec.yaml",), ("dart", "flutter"), ("dart format",), ("dart analyze",), ("dart test", "flutter test")),
    LanguageProfile("Shell", (".sh", ".bash", ".zsh"), ("Makefile",), ("bash", "sh"), ("shfmt",), ("shellcheck",), ("bats",)),
    LanguageProfile("PowerShell", (".ps1", ".psm1", ".psd1"), (), ("pwsh",), ("Invoke-Formatter",), ("PSScriptAnalyzer",), ("Pester",)),
    LanguageProfile("SQL", (".sql",), (), (), (), (), ()),
    LanguageProfile("HTML", (".html", ".htm"), (), (), ("prettier",), ("html-validate",), ()),
    LanguageProfile("CSS", (".css", ".scss", ".sass", ".less"), (), (), ("prettier",), ("stylelint",), ()),
)

_BY_EXTENSION = {ext: profile for profile in PROFILES for ext in profile.extensions}


def profile_for_file(path: str | Path) -> LanguageProfile | None:
    """Return the best-known language profile for a file extension."""
    return _BY_EXTENSION.get(Path(path).suffix.lower())


def detect_languages(root: str | Path) -> list[LanguageProfile]:
    """Detect languages from a project tree without executing project content."""
    base = Path(root)
    if not base.is_dir():
        raise NotADirectoryError(base)
    found: dict[str, LanguageProfile] = {}
    ignored = {".git", ".venv", "venv", "node_modules", "target", "build", "dist", "__pycache__"}
    for path in base.rglob("*"):
        if any(part in ignored for part in path.parts):
            continue
        if not path.is_file():
            continue
        profile = _BY_EXTENSION.get(path.suffix.lower())
        if profile:
            found[profile.name] = profile
    for profile in PROFILES:
        if any(next(base.glob(manifest), None) is not None for manifest in profile.manifests):
            found[profile.name] = profile
    return [profile for profile in PROFILES if profile.name in found]
