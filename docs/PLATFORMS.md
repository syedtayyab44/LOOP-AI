# LOOP AI — Windows and Android platform plan

## Product split

LOOP uses one shared engine contract with two device experiences:

- **Windows Engine (primary):** full repository scanning, Git operations, isolated worktrees, test execution, and optional GPU-backed local inference.
- **Android Companion (initial):** device diagnostics, task controls, run history, notifications, and remote control of a paired Windows engine over an authenticated connection.
- **Android Local Mode (later):** bounded lightweight tasks and optional on-device model inference where the device and runtime support it.

Android is not treated as a Windows-like unrestricted daemon. Android background execution, storage permissions, thermal limits, and vendor GPU support vary by device and OS version. Long-running repository repair and builds should initially execute on the Windows engine.

## Hardware-aware execution

The engine reports OS, CPU logical core count, total RAM, free disk space, and an NVIDIA GPU when nvidia-smi is available. Battery data is optional and requires psutil on supported systems. Unknown hardware is reported as unknown rather than guessed.

Execution profiles are policy hints, not measured performance claims:

- mobile_or_low_resource: short tasks, small context windows, low concurrency, no assumption of a local large model.
- balanced: limit parallel work and prefer compact models.
- high_throughput: allow more parallel checks, subject to explicit resource limits.
- conservative: use minimal workloads when RAM cannot be detected.

The first detector does not enumerate AMD/Intel GPUs, benchmark throughput, control GPU power, or guarantee accelerator availability. GPU inference requires a separately configured backend; detection alone does not activate it.

## Security and resource rules

- No hidden background service or automatic startup is installed.
- No root access is required on Android.
- The user explicitly starts and stops work.
- Resource budgets and cancellation must be enforced before autonomous repair is enabled.
- Android-to-Windows pairing must use authenticated, encrypted transport; never expose an unauthenticated control port.
- Secrets remain in OS-managed secure storage or environment configuration, never in source control.

## Build sequence

1. Shared hardware diagnostics and conservative profile selection.
2. Windows installable package and local engine service with explicit start/stop.
3. Android companion app for pairing, controls, and telemetry.
4. Optional Android local inference after device compatibility testing.
5. Cross-platform integration tests on real Windows and Android devices.
