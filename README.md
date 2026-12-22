# LOOP AI ENGINE

A safety-first, self-verifying software engineering agent. LOOP audits Python repositories, records test and lint results, requests model reviews, and can generate bounded improvement proposals that are checked in an isolated Git worktree.

## Quick start (Python 3.11+)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,hardware]"
loop doctor
loop hardware
loop audit
loop run --iterations 2
```

## Hardware-aware diagnostics

Run `loop hardware` to inspect the OS, CPU core count, available RAM and disk space, optional battery status, and NVIDIA GPU details when `nvidia-smi` is available. Install the `hardware` extra for battery monitoring through psutil. The current detector does not activate GPU inference or enumerate AMD/Intel GPUs; execution profiles are advisory, not active resource throttles.

## AI review and self-improvement

Configure an OpenAI-compatible endpoint (OpenAI API or DeepSeek) using local environment variables, or select Claude's native Messages API with `LOOP_PROVIDER=anthropic` (never commit secrets):

- `LOOP_PROVIDER` (`openai` by default; `anthropic` for Claude)\n- `LOOP_MODEL_BASE_URL`
- `LOOP_MODEL_NAME`
- `LOOP_MODEL_API_KEY`

Run `loop review` to save a written review, or `loop improve --iterations 1` to ask the model for a small unified diff. The improvement loop requires a clean Git working tree, validates the patch, tests it in a disposable Git worktree, and saves a verified proposal under `.loop/proposals/`. It does not change the original source tree, commit, push, deploy, or merge. Up to three attempts are allowed per run.

See [the self-improvement guide](docs/SELF_IMPROVEMENT.md).

## Browser task agent\n\nInstall `python -m pip install -e ".[agent]"` and `python -m playwright install chromium`, configure ChatGPT/OpenAI-compatible, DeepSeek, or Claude credentials using environment variables, then run `loop agent --task "Open https://example.com and summarize it"`. See [browser agent setup and safety limits](docs/BROWSER_AGENT.md). This is bounded browser automation, not full desktop control.\n\n## Windows and Android

See [installation instructions](docs/INSTALL.md) for both platforms. The Windows CLI engine is packaged as a standalone executable in CI. The Android companion currently provides local device diagnostics (RAM, storage, battery, OS and architecture); secure pairing and remote engine controls are not implemented yet. See [platform architecture](docs/PLATFORMS.md).

## Safety boundaries

- Bounded audit cycles and bounded improvement attempts; no infinite self-execution.
- Model output is untrusted text, never executed as shell commands.
- Unified diffs are size/file/path checked; environment files, credentials, symlinks, workflows and core safety policy are protected.
- Proposed changes are tested in a disposable worktree and exported for human review.
- No automatic edits to the original checkout, pushes, deployments, or merges.
- Passing tests are evidence, not proof of correctness or security.

## Current scope

Implemented: CLI diagnostics, hardware snapshot/profile hints, pytest/Ruff audit, JSON reports, optional model review, bounded diff proposals, static patch validation, disposable-worktree verification, Windows packaging workflow, and Android diagnostics app shell.

Not yet implemented: full Windows desktop/app control, authenticated Android-to-Windows pairing, real adaptive CPU/RAM/GPU throttling, AMD/Intel GPU discovery, local model inference, long-running task queue, benchmark history, signed production installers, and automatic pull-request creation.
