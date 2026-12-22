# LOOP AI ENGINE — Roadmap

## Release 0.1: Verification core
- [x] CLI diagnostics and bounded audit cycles
- [x] pytest and Ruff checks
- [x] JSON audit reports
- [x] Optional OpenAI-compatible review endpoint
- [x] GitHub Actions CI
- [x] Static validation for proposed unified diffs
- [x] Protected paths and hard limits

## Release 0.15: Cross-platform hardware foundation
- [x] Detect OS, CPU cores, RAM, and free disk space
- [x] Optional battery reporting through psutil
- [x] Optional NVIDIA GPU discovery through nvidia-smi
- [x] Conservative hardware profile hints and CLI output
- [x] Define Windows engine and Android companion architecture
- [x] Windows x64 CLI executable build and smoke test
- [x] Android debug APK build and native device diagnostics screen
- [ ] Add AMD/Intel GPU discovery and real workload benchmarks
- [ ] Enforce adaptive CPU/RAM/battery budgets in task execution

## Release 0.2: Controlled repair proposals
- [x] Build a bounded repository context while excluding secret files and symlinks
- [x] Redact common embedded API-key/password assignments from model context
- [x] Collect audit failures and relevant source context
- [x] Ask configured model for a unified diff
- [x] Validate diff with the safety policy
- [x] Apply candidates only in a disposable Git worktree after the user runs the command
- [x] Run tests and static checks against the worktree source, not the original checkout
- [x] Revert failed candidates and export only verified patches
- [x] Keep original source tree unchanged; never auto-merge or auto-push

## Release 0.25: Browser task agent (in progress)
- [ ] Visible Playwright browser control with bounded action and planning budgets
- [ ] Safe navigation, page reading, ordinary form fill, and guarded clicks
- [ ] Block credentials, payment fields, downloads, form submission, and destructive actions
- [ ] OpenAI-compatible model support for ChatGPT API and DeepSeek
- [ ] Native Anthropic Messages API support for Claude
- [ ] Browser task integration tests and CI verification
- [ ] Windows desktop application control and Android-to-Windows pairing (not implemented)

## Release 0.3: Measured improvement
- [ ] Benchmark baselines and regression comparisons
- [ ] Reproducible experiment records
- [ ] Model/provider adapters and cost accounting
- [ ] Retry budgets, cancellation, and crash recovery
- [ ] Human-approved GitHub pull requests

## Release 1.0: Reliable agent operations
- [ ] Durable task queue and resumable runs
- [ ] Sandboxed execution with resource limits
- [ ] Audit log and policy versioning
- [ ] Observability dashboard and alerts
- [ ] Threat model and independent security review

## Verification evidence

- CI: [22 tests passed and Ruff passed](https://github.com/syedtayyab44/LOOP-AI/actions/runs/51077157865).
- Cross-platform build: [Windows executable and Android APK uploaded as workflow artifacts](https://github.com/syedtayyab44/LOOP-AI/actions/runs/51077157752).

A roadmap checkbox is not a claim of implementation. Each item moves to complete only after code, tests, and CI evidence exist. A GitHub Release is published only after a version tag triggers both platform builds successfully.
