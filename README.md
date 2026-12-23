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

- `LOOP_PROVIDER` (`openai` by default; `anthropic` for Claude)
- `LOOP_MODEL_BASE_URL`
- `LOOP_MODEL_NAME`
- `LOOP_MODEL_API_KEY`

Run `loop review` to save a written review, or `loop improve --iterations 1` to ask the model for a small unified diff. The improvement loop requires a clean Git working tree, validates the patch, tests it in a disposable Git worktree, and saves a verified proposal under `.loop/proposals/`. It does not change the original source tree, commit, push, deploy, or merge. Up to three attempts are allowed per run.

See [the self-improvement guide](docs/SELF_IMPROVEMENT.md).

## Chat-driven project builder

Configure a model using the provider settings above, then run:

```powershell
loop build --prompt "Create a FastAPI task API with SQLite and pytest tests" --output ./my-task-api
```

LOOP asks the configured model for a structured project manifest, validates every path and file size, and performs non-executing syntax checks for Python, JSON manifests, and TOML project metadata before writing files into a new or empty output directory. It never overwrites existing files, executes generated code, installs packages, or creates/pushes a GitHub repository automatically. The Windows desktop workspace also includes a Project Builder page and a Self-Improve page that runs the existing bounded proposal/verification workflow against a clean Git repository. Review the output, install dependencies only after inspecting manifests, run project tests in a disposable environment, and publish it as a separate repository only after review.

## Browser task agent

Install `python -m pip install -e ".[agent]"` and `python -m playwright install chromium`, configure OpenAI-compatible, DeepSeek, or Claude credentials using environment variables, then run `loop agent --task "Open https://example.com and summarize it"`. See [browser agent setup and safety limits](docs/BROWSER_AGENT.md). This is bounded browser automation, not full desktop control.

## Windows and Android

See [installation instructions](docs/INSTALL.md) for both platforms. The Windows CLI engine is packaged as a standalone executable in CI. The Android companion currently provides local device diagnostics (RAM, storage, battery, OS and architecture); secure pairing and remote engine controls are not implemented yet. See [platform architecture](docs/PLATFORMS.md).

## Safety boundaries

- Bounded audit cycles and bounded improvement attempts; no infinite self-execution.
- Model output is untrusted text, never executed as shell commands.
- Unified diffs are size/file/path checked; environment files, credentials, symlinks, workflows and core safety policy are protected.
- Proposed changes are tested in a disposable worktree and exported for human review.
- No automatic edits to the original checkout, pushes, deployments, or merges.
- Passing tests are evidence, not proof of correctness or security.

## Current scope

Implemented: Windows GUI-first AI workspace and separate CLI, OpenAI/DeepSeek/Claude chat, optional local Ollama inference, OS credential-manager API-key storage, visible bounded browser agent, SQLite task journal with cooperative browser-task cancellation, localhost/private-network browser blocking, CLI diagnostics, hardware snapshot/profile hints, pytest/Ruff audit, JSON reports, bounded diff proposals, static patch validation, disposable-worktree verification, Android provider chat with Android Keystore API-key encryption, and Windows/Android build workflows. A gated Windows desktop UI-action adapter is present as an opt-in API, but it is not yet exposed as a full AI-controlled desktop workflow.

Not yet implemented: authenticated Android-to-Windows pairing and Android task execution, a complete Windows desktop-control agent with screen understanding and user approval UX, automatic resumption/dispatch of queued work after restart, active CPU/RAM/GPU throttling, AMD/Intel GPU discovery, benchmark history, signed production installers, and end-to-end tests on physical Windows/Android devices.


## Desktop AI workspace

Install the desktop dependencies and launch the graphical workspace:

\`\`\`powershell
python -m pip install -e ".[desktop]"
loop app
\`\`\`

Open **Settings / API key**, choose OpenAI, DeepSeek, or Claude, enter the model ID and API key, and save. API keys are stored through the operating system credential manager using Python Keyring; they are not written into LOOP's JSON settings file. Provider API usage may incur charges.

On Windows, double-click `LOOP-AI.exe` for the graphical workspace. `LOOP-AI-CLI.exe` retains command-line tools. For source installs, use `loop app`. The desktop workspace includes:
- Chat UI with conversation context and provider selection.
- Voice input through a click-to-record microphone action (audio is sent to Google Web Speech recognition for transcription); spoken replies use the local Windows speech engine and can be toggled off.
- Visible browser-agent task panel with a bounded planner/action budget.
- Activity output and explicit task status.
- A visible browser session that prefers installed Microsoft Edge or Chrome.

The browser agent is not unrestricted Windows desktop control. It cannot handle passwords, payment data, OTPs, submit forms, make purchases, transfer funds, delete data, or publish content. Local/private network destinations are blocked. Browser automation requires an installed Edge/Chrome browser or a Playwright Chromium installation.

The Android application supports native chat with OpenAI, DeepSeek and Claude. Android Voice Mode adds push-to-talk speech recognition through the device speech service and optional spoken replies through Android TextToSpeech; microphone permission is requested only when voice input is first used. API keys are encrypted with Android Keystore. Android-to-Windows pairing and cross-device task control are not yet implemented. Desktop browser tasks are journaled in SQLite and can be cancelled at safe checkpoints; queue recovery requeues expired leases but does not yet automatically resume all work after restart. Local Ollama inference is available on Windows when Ollama is installed and running locally. Self-improvement remains a proposal-and-verification workflow; it does not self-merge or self-deploy.

## Polyglot language engine

LOOP includes a language catalog for Rust, Python, JavaScript, TypeScript, Go, Java,
Kotlin, C, C++, C#, PHP, Ruby, Swift, Dart, Shell, PowerShell, SQL, HTML and CSS.
The catalog detects source types from file extensions and common manifests without
running project code. A dependency-free Rust workspace crate provides the systems
language-detection core; Python exposes the project-tree detection API.

Language-specific formatters, linters, runtimes and test tools are recorded as
metadata. Execution remains a separate, approval-gated step and must use an
isolated workspace. See [polyglot language support](docs/LANGUAGE_SUPPORT.md).
