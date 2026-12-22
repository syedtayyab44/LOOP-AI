# LOOP AI ENGINE

A safety-first, self-verifying software engineering agent. This first MVP audits a Python repository, runs test and lint checks, stores reports, and can request a review from an OpenAI-compatible model.

## Quick start (Python 3.11+)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
loop doctor
loop audit
loop run --iterations 2
```

## Optional AI review
Set `LOOP_MODEL_BASE_URL`, `LOOP_MODEL_NAME`, and `LOOP_MODEL_API_KEY` as local environment variables (never commit secrets), then run `loop review`. The response is saved as a Markdown proposal, not executed or applied.

## Safety
- Bounded cycles (1–5); no infinite self-execution.
- Only fixed local checks run: pytest and Ruff.
- Model output is untrusted text and is never executed.
- No automatic edits, pushes, deployments, or credential access.
- Human review and passing CI are required before merging.

## MVP status
Implemented: diagnostics, pytest/Ruff audit, JSON reports, bounded audit cycles, optional AI review, and GitHub Actions CI.
Planned: isolated Git worktrees, patch proposals with diffs, benchmark tracking, and human-approved pull requests.
