# LOOP AI Browser Agent

The optional browser agent controls a visible Chromium session using Playwright. It is a user-directed task runner, not a hidden background service.

## Install

```powershell
python -m pip install -e ".[agent]"
python -m playwright install chromium
```

## Configure a model

LOOP supports OpenAI-compatible chat-completions providers (including OpenAI API and DeepSeek) and Anthropic's Messages API (Claude).

OpenAI-compatible example:

```powershell
$env:LOOP_PROVIDER="openai"
$env:LOOP_MODEL_BASE_URL="https://api.openai.com/v1"
$env:LOOP_MODEL_NAME="YOUR_MODEL_NAME"
$env:LOOP_MODEL_API_KEY="YOUR_API_KEY"
```

DeepSeek uses its OpenAI-compatible endpoint:

```powershell
$env:LOOP_PROVIDER="openai"
$env:LOOP_MODEL_BASE_URL="https://api.deepseek.com"
$env:LOOP_MODEL_NAME="deepseek-chat"
$env:LOOP_MODEL_API_KEY="YOUR_DEEPSEEK_KEY"
```

Claude:

```powershell
$env:LOOP_PROVIDER="anthropic"
$env:LOOP_MODEL_NAME="YOUR_CLAUDE_MODEL_ID"
$env:LOOP_MODEL_API_KEY="YOUR_ANTHROPIC_KEY"
```

Do not put keys in source files, screenshots, task prompts, or Git commits. Environment variables set in one PowerShell window apply only to that window.

## Run a task

```powershell
loop agent --task "Open https://example.com and summarize the page" --steps 4
```

The browser opens visibly. Page text is sent to the configured model provider for planning, so do not run tasks on pages containing highly sensitive personal or business information unless that provider is approved for it. Each task is limited to at most 8 planning rounds and 12 browser actions. The browser closes when the task ends.

## Current tool set

- Navigate to HTTP/HTTPS pages.
- Click visible text.
- Fill ordinary non-sensitive form fields.
- Use limited navigation keys.
- Read page text for summarization and planning.

## Safety limits

- Browser page content is untrusted input; it cannot change the user's task or system instructions.
- No shell, PowerShell, arbitrary Python, JavaScript evaluation, file-system access, downloads, or uploads are exposed to the model.
- Password, payment, card, OTP, and secret fields are blocked.
- Form submission and common destructive/transactional clicks are blocked.
- No purchases, payments, transfers, account deletion, publishing, or background hidden control.
- The task ends when its bounded action/step budget is exhausted.

This is browser automation only. It is not yet full Windows desktop control and cannot operate arbitrary desktop applications. Human interaction remains required for sensitive or irreversible actions.
