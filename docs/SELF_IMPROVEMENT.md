# LOOP AI — Self-improvement workflow

LOOP can request a unified diff from a configured OpenAI-compatible model, statically validate it, and test it in a disposable Git worktree.

## Run

1. Install development tools: `python -m pip install -e ".[dev]"`.
2. Configure `LOOP_MODEL_BASE_URL`, `LOOP_MODEL_NAME`, and `LOOP_MODEL_API_KEY` in the local environment.
3. Ensure the repository working tree is clean and committed.
4. Run `loop improve --iterations 1` (up to 3 bounded attempts).

A successful run writes a patch and JSON report under `.loop/proposals/`. It does not modify the original source tree, create commits, push branches, deploy, or merge changes. Review the diff and apply it manually only after inspecting it.

The model sees a bounded selection of source, test, configuration, and documentation files. Environment files, credential-named files, virtual environments, build output, and Git metadata are excluded. Proposed changes to protected safety policy and workflow files are rejected.

## Limitations

The improvement loop needs a configured model endpoint and local Git, pytest, and Ruff. It is a verified proposal generator, not an unrestricted self-modifying process. A passing test suite is evidence, not proof of correctness or security.
