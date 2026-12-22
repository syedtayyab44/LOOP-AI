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
- [ ] Add AMD/Intel GPU discovery and real workload benchmarks
- [ ] Enforce adaptive CPU/RAM/battery budgets in task execution

## Release 0.2: Controlled repair proposals
- [ ] Build a repository map without reading secret files
- [ ] Collect failing test output and relevant source context
- [ ] Ask configured model for a unified diff
- [ ] Validate diff with the safety policy
- [ ] Apply only in a disposable Git worktree after explicit opt-in
- [ ] Run tests and static checks after applying
- [ ] Export a patch artifact; never auto-merge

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

A roadmap checkbox is not a claim of implementation. Each item moves to complete only after code, tests, and CI evidence exist.
