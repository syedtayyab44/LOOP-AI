# Polyglot language support

LOOP AI is moving toward a polyglot engineering architecture. Python remains the
current orchestration/UI foundation, Kotlin remains the Android application
language, and Rust is introduced as a compiled systems-core workspace.

## Initial language catalog

The registry recognizes Rust, Python, JavaScript, TypeScript, Go, Java, Kotlin,
C, C++, C#, PHP, Ruby, Swift, Dart, Shell, PowerShell, SQL, HTML and CSS.

Detection uses file extensions and common project manifests. It is metadata-only:
LOOP does not execute a detected runtime, install packages, or run a project's
build scripts as part of detection.

## Toolchain-aware validation

The catalog records the usual runtime, formatter, linter and test runner for each
language. These are recommendations, not authorization to execute commands.
Before running a build or test, LOOP must inspect project manifests, resolve the
toolchain, use an isolated workspace, apply time/resource/network limits, and
request approval for operations that can publish, delete, or modify host state.

## Architecture direction

- Rust: portable core services, language registry, process supervision and future
  sandbox coordination.
- Python: AI providers, planning, orchestration and compatibility layer.
- Kotlin: Android companion.
- TypeScript/JavaScript: web interfaces and Node.js projects.
- Go, Java, C/C++, C#, PHP, Ruby, Swift, Dart and scripting languages:
  project-specific generation and validation adapters.

The Rust crate is currently a tested language-detection primitive, not yet a
replacement for the Python application or a complete sandbox.
