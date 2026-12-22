# LOOP AI — Windows and Android platforms

## Product split

LOOP has two device experiences with different responsibilities:

- **Windows Engine (primary):** Python CLI plus a native Tk desktop workspace for provider-backed chat, visible browser tasks, audit and bounded improvement proposals. CI packages a standalone Windows executable.
- **Android Companion (initial):** a native Kotlin chat app with OpenAI, DeepSeek and Claude provider connections; API keys are encrypted with Android Keystore.
- **Android Local Mode (later):** bounded lightweight tasks and optional on-device model inference where the device and runtime support it.

The Android app now has native provider-backed chat for multiple providers. API keys are encrypted using Android Keystore and requests go directly to provider HTTPS APIs. Its Project Builder requests a bounded JSON file manifest from the selected provider, rejects unsafe paths and oversized files, and exports a ZIP through Android's Storage Access Framework. It does not execute generated code or install dependencies. It is not yet paired with the Windows engine; Android task execution and cross-device task orchestration are not implemented. Windows now has a SQLite task journal, cooperative browser-task cancellation, an optional local Ollama provider, a desktop project builder, and a Self-Improve page that uses disposable Git worktrees. A guarded Windows UI automation adapter exists as a library API, but a full screenshot/vision-driven desktop agent and approval UI are not complete. Long-running repository repair and builds should initially execute on Windows.

## Hardware-aware execution

The Python engine reports OS, CPU logical core count, total RAM, free disk space, and NVIDIA GPU details when `nvidia-smi` is available. Battery data is optional and requires the `hardware` extra (`psutil`). Android reads device diagnostics through native Android APIs.

Execution profiles are advisory, not measured performance claims or active throttles:

- `mobile_or_low_resource`: short tasks, small context windows, low concurrency.
- `balanced`: limit parallel work and prefer compact models.
- `high_throughput`: allow more parallel checks, subject to explicit resource limits.
- `conservative`: use minimal workloads when RAM cannot be detected.

The Python detector does not enumerate AMD/Intel GPUs, benchmark throughput, control GPU power, or guarantee accelerator availability. GPU inference requires a separately configured backend; detection alone does not activate it.

## Security and resource rules

- No hidden background service or automatic startup is installed.
- No root access is required on Android.
- The user explicitly starts and stops work.
- Resource budgets and cancellation must be enforced before autonomous repair is enabled.
- Android-to-Windows pairing must use authenticated, encrypted transport; never expose an unauthenticated control port.
- Secrets remain in OS-managed secure storage or environment configuration, never in source control.

## Build and release

- Windows: GitHub Actions builds a GUI-first `LOOP-AI.exe` plus a separate `LOOP-AI-CLI.exe`; CI smoke-tests both on Windows x64. The executable includes the desktop workspace, Keyring and Playwright libraries; an installed Edge/Chrome or Playwright Chromium browser is still required for browser tasks.
- Android: GitHub Actions builds a debug-signed APK from the native Kotlin app.
- A Git tag matching `v*` triggers both builds and publishes their artifacts together as a GitHub Release.
- Debug APKs are suitable for testing, not Play Store distribution. A production Android release needs a protected signing key and release build configuration.
- Windows builds include a GUI-first desktop executable and a separate CLI executable; they are not yet a signed installer or Windows service. Double-click `LOOP-AI.exe` to launch the desktop workspace.

## Remaining platform work

1. Authenticated, encrypted Android-to-Windows pairing and Android task dispatch.
2. Full Windows desktop agent with screenshot understanding, per-action user approval and safe recovery.
3. Automatic queued-task dispatch/resumption after process restart and richer run telemetry.
4. Explicit Windows service lifecycle and robust installer/uninstaller.
5. Active resource budgets, cancellation and thermal/battery-aware scheduling.
6. AMD/Intel GPU discovery and benchmark history.
7. Device compatibility and integration tests on real Windows and Android hardware.
