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
- [x] Visible Playwright browser controller with bounded action and planning budgets (code implemented; live-browser smoke test pending)
- [x] HTTP/HTTPS navigation, page reading, ordinary form fill, and guarded clicks
- [x] Block credential/payment/OTP fields, downloads, form submission, and common destructive actions
- [x] OpenAI-compatible model support for OpenAI API and DeepSeek
- [x] Native Anthropic Messages API support for Claude
- [x] Planner and browser safety unit tests; CI passes
- [ ] Live Playwright end-to-end browser smoke test (CI run pending)
- [x] Windows desktop chat workspace with OpenAI, DeepSeek and Claude API configuration (Windows GUI + CLI builds and smoke tests passed)
- [x] Android provider-backed chat with Android Keystore key encryption (Android debug APK build passed)
- [x] Android prompt-driven project manifest generation with path/size checks and ZIP export (build verification pending)
- [ ] Full Windows desktop agent with screenshot/vision, safe action approvals and recovery
- [ ] Authenticated Android-to-Windows pairing and Android task dispatch
- [x] SQLite-backed browser task journal and cooperative cancellation checkpoints
- [x] Optional local Ollama inference adapter (requires Ollama installed locally)

## Release 0.3: Measured improvement
- [ ] Benchmark baselines and regression comparisons
- [ ] Reproducible experiment records
- [ ] Model/provider adapters and cost accounting
- [x] Cooperative cancellation for active browser tasks
- [ ] End-to-end retry budgets and automatic crash recovery/resumption
- [x] Windows desktop UI for bounded self-improvement proposals (proposal-only; no automatic merge/push)
- [ ] Human-approved GitHub pull requests

## Release 1.0: Reliable agent operations
- [x] SQLite durable task journal and expired-lease recovery
- [ ] Automatic queued-task dispatch and full resumable run state
- [ ] Sandboxed execution with resource limits
- [ ] Audit log and policy versioning
- [ ] Observability dashboard and alerts
- [ ] Threat model and independent security review

## Verification evidence

- CI: [30 tests passed and Ruff passed](https://github.com/syedtayyab44/LOOP-AI/actions/runs/51079869560) on commit `d7c88367`.
- Cross-platform build: [Windows x64 executable smoke test passed and Android debug APK built](https://github.com/syedtayyab44/LOOP-AI/actions/runs/51079869544). Artifacts are attached to that workflow run.

A roadmap checkbox is not a claim of implementation. Each item moves to complete only after code, tests, and CI evidence exist. A GitHub Release is published only after a version tag triggers both platform builds successfully.
