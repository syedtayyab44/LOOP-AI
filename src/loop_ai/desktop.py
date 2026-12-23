from __future__ import annotations

import json
import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from loop_ai.agent import run_browser_task
from loop_ai.improve import ImprovementError, run_improvement
from loop_ai.project import ProjectBuildError, build_project
from loop_ai.provider import ProviderError, request_chat
from loop_ai.runtime import TaskQueue

APP_BG = "#0b1017"
SIDEBAR = "#111923"
PANEL = "#17212d"
PANEL_HI = "#202d3b"
TEXT = "#edf3f8"
MUTED = "#9aaabd"
ACCENT = "#71e2be"
PROVIDERS = {
    "OpenAI": ("openai", "https://api.openai.com/v1", "gpt-4.1-mini"),
    "DeepSeek": ("openai", "https://api.deepseek.com/v1", "deepseek-chat"),
    "Claude": ("anthropic", "https://api.anthropic.com", "claude-sonnet-4-5-20250929"),
    "Local Ollama": ("ollama", "http://127.0.0.1:11434", "qwen2.5:7b"),
}


def _config_dir() -> Path:
    root = Path(os.getenv("APPDATA") or Path.home())
    path = root / "LOOP-AI"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load_config() -> dict:
    path = _config_dir() / "settings.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"provider": "DeepSeek", "model": "deepseek-chat", "base_url": "https://api.deepseek.com/v1"}


def _save_config(config: dict) -> None:
    path = _config_dir() / "settings.json"
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")


class LoopDesktop:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("LOOP AI — Your AI workspace")
        self.root.geometry("1180x780")
        self.root.minsize(860, 600)
        self.root.configure(bg=APP_BG)
        self.config = _load_config()
        self.events: queue.Queue = queue.Queue()
        self.history: list[dict[str, str]] = []
        self.busy = False
        self.speak_replies = bool(self.config.get("voice_replies", False))
        self.cancel_event: threading.Event | None = None
        self.active_task_id: str | None = None
        self.task_queue = TaskQueue(_config_dir() / "tasks.sqlite3")
        self.task_queue.recover()
        self._style()
        self._build()
        self.root.after(120, self._drain_events)

    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=APP_BG)
        style.configure("Side.TFrame", background=SIDEBAR)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=APP_BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=APP_BG, foreground=MUTED)
        style.configure("Title.TLabel", background=APP_BG, foreground=TEXT, font=("Segoe UI Semibold", 18))
        style.configure("Side.TLabel", background=SIDEBAR, foreground=TEXT)
        style.configure("TButton", background=PANEL_HI, foreground=TEXT, borderwidth=0, padding=(12, 9))
        style.map("TButton", background=[("active", "#2a3a4c")])
        style.configure("Accent.TButton", background=ACCENT, foreground="#08120f", font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#8af0ce")])
        style.configure("TEntry", fieldbackground=PANEL_HI, foreground=TEXT, insertcolor=TEXT, borderwidth=0, padding=9)
        style.configure("TCombobox", fieldbackground=PANEL_HI, foreground=TEXT, background=PANEL_HI, arrowcolor=TEXT)
        style.configure("Vertical.TScrollbar", background=PANEL, troughcolor=SIDEBAR, bordercolor=SIDEBAR)

    def _build(self) -> None:
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        side = ttk.Frame(shell, style="Side.TFrame", width=220)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="◉  LOOP AI", style="Side.TLabel", font=("Segoe UI Semibold", 18)).pack(anchor="w", padx=20, pady=(24, 4))
        ttk.Label(side, text="YOUR PERSONAL AI WORKSPACE", style="Side.TLabel", foreground=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=21, pady=(0, 28))
        ttk.Button(side, text="＋   New chat", command=self._new_chat).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="◎   AI Chat", command=lambda: self._show_page("chat")).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="▣   Project Builder", command=lambda: self._show_page("builder")).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="⟳   Self-Improve", command=lambda: self._show_page("improve")).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="⌘   Browser Agent", command=lambda: self._show_page("agent")).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="◷   Activity", command=lambda: self._show_page("activity")).pack(fill="x", padx=14, pady=4)
        ttk.Button(side, text="⚙   Settings / API key", command=self._settings).pack(side="bottom", fill="x", padx=14, pady=18)
        ttk.Label(side, text="Bounded execution • Your control", style="Side.TLabel", foreground=MUTED, font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=18, pady=6)

        main = ttk.Frame(shell)
        main.pack(side="left", fill="both", expand=True, padx=24, pady=20)
        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 16))
        self.page_title = ttk.Label(header, text="AI Chat", style="Title.TLabel")
        self.page_title.pack(side="left")
        self.model_var = tk.StringVar(value=self.config.get("provider", "DeepSeek"))
        self.model_pick = ttk.Combobox(header, textvariable=self.model_var, values=list(PROVIDERS), state="readonly", width=14)
        self.model_pick.pack(side="right")
        self.model_pick.bind("<<ComboboxSelected>>", self._provider_changed)
        self.status = ttk.Label(main, text=self._provider_status(self.model_var.get()), style="Muted.TLabel")
        self.status.pack(anchor="w", pady=(0, 10))

        self.pages = ttk.Frame(main)
        self.pages.pack(fill="both", expand=True)
        self.chat_page = ttk.Frame(self.pages)
        self.agent_page = ttk.Frame(self.pages)
        self.activity_page = ttk.Frame(self.pages)
        self.builder_page = ttk.Frame(self.pages)
        self.improve_page = ttk.Frame(self.pages)
        self._build_chat()
        self._build_agent()
        self._build_activity()
        self._build_project_builder()
        self._build_self_improve()
        self._show_page("chat")

    def _build_chat(self) -> None:
        self.chat_log = tk.Text(self.chat_page, bg=APP_BG, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat", padx=16, pady=14, font=("Segoe UI", 11), state="disabled")
        self.chat_log.pack(fill="both", expand=True)
        self.chat_log.tag_configure("you", foreground=ACCENT, font=("Segoe UI Semibold", 10))
        self.chat_log.tag_configure("loop", foreground="#8db7ff", font=("Segoe UI Semibold", 10))
        self.chat_log.tag_configure("body", foreground=TEXT, spacing3=12)
        self.chat_log.tag_configure("system", foreground=MUTED, font=("Segoe UI", 9))
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", "LOOP AI\n", "loop")
        self.chat_log.insert("end", "Your workspace for thinking, building and getting work done.\n\n", "body")
        self.chat_log.insert("end", "Connect OpenAI, DeepSeek or Claude in Settings. Your API key is stored through the operating system credential manager.\n", "system")
        self.chat_log.configure(state="disabled")
        bar = ttk.Frame(self.chat_page)
        bar.pack(fill="x", pady=(12, 0))
        self.chat_input = tk.Text(bar, height=3, bg=PANEL, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat", padx=12, pady=10, font=("Segoe UI", 11))
        self.chat_input.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.chat_input.bind("<Control-Return>", lambda _e: self._send_chat())
        ttk.Button(bar, text="🎙 Voice input", command=self._voice_input).pack(side="right", padx=(0, 8), anchor="s")
        self.voice_reply_button = ttk.Button(bar, text=("🔊 Voice on" if self.speak_replies else "🔈 Voice off"), command=self._toggle_voice_replies)
        self.voice_reply_button.pack(side="right", padx=(0, 8), anchor="s")
        ttk.Button(bar, text="Send  ↑", style="Accent.TButton", command=self._send_chat).pack(side="right", padx=(0, 8), anchor="s")

    def _build_agent(self) -> None:
        ttk.Label(self.agent_page, text="Give LOOP a browser task", style="Title.TLabel").pack(anchor="w", pady=(12, 8))
        ttk.Label(self.agent_page, text="The agent opens a visible browser, plans actions and verifies what it can observe. It cannot submit forms, purchase, transfer, delete, publish or handle credentials.", style="Muted.TLabel", wraplength=760).pack(anchor="w", pady=(0, 16))
        self.task_input = tk.Text(self.agent_page, height=6, bg=PANEL, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Segoe UI", 11))
        self.task_input.pack(fill="x", pady=(0, 12))
        controls = ttk.Frame(self.agent_page)
        controls.pack(fill="x")
        ttk.Button(controls, text="Run browser task", style="Accent.TButton", command=self._run_agent).pack(side="left")
        ttk.Button(controls, text="Cancel task", command=self._cancel_task).pack(side="left", padx=8)
        ttk.Label(controls, text="Persistent queue • Max 8 planning rounds • Max 12 browser actions", style="Muted.TLabel").pack(side="left", padx=8)
        self.agent_output = tk.Text(self.agent_page, bg=SIDEBAR, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Consolas", 10), state="disabled")
        self.agent_output.pack(fill="both", expand=True, pady=(16, 0))

    def _build_activity(self) -> None:
        ttk.Label(self.activity_page, text="Activity & run reports", style="Title.TLabel").pack(anchor="w", pady=(12, 12))
        self.activity_output = tk.Text(self.activity_page, bg=SIDEBAR, fg=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Consolas", 10), state="disabled")
        self.activity_output.pack(fill="both", expand=True)
        self._write(self.activity_output, "LOOP starts work only when you submit a task.\nRuns are bounded and visible.\nAutomatic code changes are proposals; they are never silently merged or deployed.\n")

    def _build_project_builder(self) -> None:
        ttk.Label(self.builder_page, text="Build a complete project", style="Title.TLabel").pack(anchor="w", pady=(12, 8))
        ttk.Label(self.builder_page, text="Describe the app, website, API or tool. LOOP generates a structured project and runs non-executing syntax checks before writing files.", style="Muted.TLabel", wraplength=760).pack(anchor="w", pady=(0, 12))
        self.project_prompt = tk.Text(self.builder_page, height=8, bg=PANEL, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Segoe UI", 11))
        self.project_prompt.pack(fill="x", pady=(0, 12))
        ttk.Label(self.builder_page, text="Output folder (must be new or empty)", style="Muted.TLabel").pack(anchor="w")
        self.project_output = tk.StringVar(value=str(Path.home() / "LOOP-Projects" / "new-project"))
        ttk.Entry(self.builder_page, textvariable=self.project_output).pack(fill="x", pady=(4, 12))
        controls = ttk.Frame(self.builder_page)
        controls.pack(fill="x")
        ttk.Button(controls, text="Generate project", style="Accent.TButton", command=self._run_project_build).pack(side="left")
        ttk.Label(controls, text="No generated code is executed and no packages are installed.", style="Muted.TLabel").pack(side="left", padx=12)
        self.project_output_log = tk.Text(self.builder_page, bg=SIDEBAR, fg=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Consolas", 10), state="disabled")
        self.project_output_log.pack(fill="both", expand=True, pady=(14, 0))

    def _build_self_improve(self) -> None:
        ttk.Label(self.improve_page, text="LOOP self-development", style="Title.TLabel").pack(anchor="w", pady=(12, 8))
        ttk.Label(self.improve_page, text="Inspect a clean Git repository, request a bounded improvement proposal, validate the patch and test it in a disposable Git worktree. The original repository is never silently edited, committed, pushed or merged.", style="Muted.TLabel", wraplength=760).pack(anchor="w", pady=(0, 12))
        ttk.Label(self.improve_page, text="Repository folder (must be a clean Git working tree)", style="Muted.TLabel").pack(anchor="w")
        self.improve_repo = tk.StringVar(value=str(Path.cwd()))
        ttk.Entry(self.improve_page, textvariable=self.improve_repo).pack(fill="x", pady=(4, 12))
        ttk.Button(self.improve_page, text="Analyze & propose improvement", style="Accent.TButton", command=self._run_self_improve).pack(anchor="w")
        self.improve_output = tk.Text(self.improve_page, bg=SIDEBAR, fg=TEXT, wrap="word", relief="flat", padx=14, pady=12, font=("Consolas", 10), state="disabled")
        self.improve_output.pack(fill="both", expand=True, pady=(14, 0))

    def _run_self_improve(self) -> None:
        repo = self.improve_repo.get().strip()
        if not repo or self.busy:
            return
        self._write(self.improve_output, "\n> SELF-IMPROVE: " + repo + "\n")
        self._start_worker("self-improvement", lambda: self._self_improve_worker(repo))

    def _self_improve_worker(self, repo: str) -> None:
        try:
            result = run_improvement(Path(repo), iterations=1, env=self._credentials())
            self.events.put(("improve_ok", result))
        except (ImprovementError, ProviderError, OSError, ValueError) as exc:
            self.events.put(("error", str(exc)))

    def _run_project_build(self) -> None:
        prompt = self.project_prompt.get("1.0", "end").strip()
        output = self.project_output.get().strip()
        if not prompt or not output or self.busy:
            return
        self._write(self.project_output_log, f"\n> BUILD: {prompt[:500]}\nTarget: {output}\n")
        self._start_worker("project build", lambda: self._project_worker(prompt, output))

    def _project_worker(self, prompt: str, output: str) -> None:
        try:
            result = build_project(prompt, Path(output), env=self._credentials())
            self.events.put(("project_ok", result))
        except (ProjectBuildError, ProviderError, OSError, ValueError) as exc:
            self.events.put(("error", str(exc)))

    def _show_page(self, name: str) -> None:
        for page in (self.chat_page, self.agent_page, self.activity_page, self.builder_page, self.improve_page):
            page.pack_forget()
        page = {"chat": self.chat_page, "agent": self.agent_page, "activity": self.activity_page, "builder": self.builder_page, "improve": self.improve_page}[name]
        page.pack(fill="both", expand=True)
        self.page_title.configure(text={"chat": "AI Chat", "agent": "Browser Agent", "activity": "Activity", "builder": "Project Builder", "improve": "Self-Improve"}[name])

    def _provider_changed(self, _event=None) -> None:
        provider = self.model_var.get()
        api_name, base_url, model = PROVIDERS[provider]
        self.config.update(provider=provider, api_provider=api_name, base_url=base_url, model=model)
        _save_config(self.config)
        self.status.configure(text=self._provider_status(provider))

    def _provider_status(self, name: str) -> str:
        api_provider, _base_url, _model = PROVIDERS[name]
        if api_provider == "ollama":
            return "Local Ollama selected • connection is checked when you send a message"
        try:
            import keyring
            saved = bool(keyring.get_password("loop-ai-engine", name))
        except Exception:  # noqa: BLE001
            return f"{name} selected • secure credential storage unavailable"
        if saved:
            return f"{name} API key found in OS credential manager • provider not yet live-tested"
        return f"{name} API key not found on this Windows account • open Settings / API key"

    def _settings(self) -> None:
        try:
            import keyring
        except ImportError:
            messagebox.showerror("Secure storage unavailable", "This build is missing the keyring package. Install the desktop extra or download the latest desktop build.")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("LOOP AI — Provider settings")
        dialog.configure(bg=APP_BG)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.geometry("520x360")
        frame = ttk.Frame(dialog, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Connect your AI provider", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        provider = tk.StringVar(value=self.config.get("provider", "DeepSeek"))
        ttk.Label(frame, text="Provider").pack(anchor="w")
        ttk.Combobox(frame, textvariable=provider, values=list(PROVIDERS), state="readonly").pack(fill="x", pady=(4, 12))
        model = tk.StringVar(value=self.config.get("model", PROVIDERS[provider.get()][2]))

        def choose_default_model(*_args) -> None:
            model.set(PROVIDERS[provider.get()][2])

        provider.trace_add("write", choose_default_model)
        ttk.Label(frame, text="Model ID").pack(anchor="w")
        ttk.Entry(frame, textvariable=model).pack(fill="x", pady=(4, 12))
        key = tk.StringVar()
        ttk.Label(frame, text="API key (stored in Windows Credential Manager / OS keyring)").pack(anchor="w")
        ttk.Entry(frame, textvariable=key, show="•").pack(fill="x", pady=(4, 8))
        saved_status = ttk.Label(
            frame,
            text=self._provider_status(provider.get()),
            style="Muted.TLabel",
            wraplength=460,
        )
        saved_status.pack(anchor="w", pady=(0, 8))

        def refresh_saved_status(*_args) -> None:
            saved_status.configure(text=self._provider_status(provider.get()))

        provider.trace_add("write", refresh_saved_status)
        ttk.Label(frame, text="Keys are not written to LOOP settings files. API usage may incur provider charges.", style="Muted.TLabel", wraplength=460).pack(anchor="w", pady=(0, 16))

        def save() -> None:
            name = provider.get()
            api_provider, base_url, default_model = PROVIDERS[name]
            try:
                if api_provider != "ollama":
                    if key.get().strip():
                        keyring.set_password("loop-ai-engine", name, key.get().strip())
                    elif not keyring.get_password("loop-ai-engine", name):
                        messagebox.showerror("API key required", "Paste an API key for this provider.", parent=dialog)
                        return
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("Secure storage error", str(exc), parent=dialog)
                return
            self.config.update(provider=name, api_provider=api_provider, base_url=base_url, model=model.get().strip() or default_model)
            _save_config(self.config)
            self.model_var.set(name)
            self.status.configure(text=self._provider_status(name))
            dialog.destroy()

        ttk.Button(frame, text="Save securely", style="Accent.TButton", command=save).pack(anchor="e")

    def _credentials(self) -> dict:
        name = self.config.get("provider", "DeepSeek")
        api_provider, default_url, default_model = PROVIDERS[name]
        if api_provider == "ollama":
            return {
                "LOOP_PROVIDER": "ollama",
                "LOOP_MODEL_BASE_URL": self.config.get("base_url", default_url),
                "LOOP_MODEL_NAME": self.config.get("model", default_model),
            }
        try:
            import keyring
        except ImportError as exc:
            raise ProviderError("Install the LOOP AI desktop build to enable secure API-key storage.") from exc
        api_key = keyring.get_password("loop-ai-engine", name)
        if not api_key:
            raise ProviderError(f"No API key saved for {name}. Open Settings / API key first.")
        return {
            "LOOP_PROVIDER": api_provider,
            "LOOP_MODEL_BASE_URL": self.config.get("base_url", default_url),
            "LOOP_MODEL_NAME": self.config.get("model", default_model),
            "LOOP_MODEL_API_KEY": api_key,
        }

    def _voice_input(self) -> None:
        if self.busy:
            return
        self.status.configure(text="Listening setup • microphone is activated only after clicking Voice input")
        self._start_worker("voice input", self._voice_worker)

    def _voice_worker(self) -> None:
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                self.events.put(("voice_status", "Listening • speak now"))
                recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = recognizer.listen(source, timeout=8, phrase_time_limit=45)
            # Explicitly user-triggered recognition; Google Web Speech endpoint processes the audio.
            transcript = recognizer.recognize_google(audio)
            self.events.put(("voice_input_ok", transcript))
        except ImportError:
            self.events.put(("error", "Voice input needs SpeechRecognition and PyAudio. Reinstall the latest LOOP AI desktop build."))
        except Exception as exc:  # noqa: BLE001
            self.events.put(("error", f"Voice input failed: {exc}"))

    def _toggle_voice_replies(self) -> None:
        self.speak_replies = not self.speak_replies
        self.config["voice_replies"] = self.speak_replies
        _save_config(self.config)
        self.voice_reply_button.configure(text=("🔊 Voice on" if self.speak_replies else "🔈 Voice off"))
        self.status.configure(text=("Spoken replies enabled • Windows local speech" if self.speak_replies else "Spoken replies disabled"))

    def _speak_reply(self, content: str) -> None:
        if not self.speak_replies:
            return
        def speak() -> None:
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.say(content[:3500])
                engine.runAndWait()
                engine.stop()
            except Exception as exc:  # noqa: BLE001
                self.events.put(("voice_status", f"Speech output unavailable: {exc}"))
        threading.Thread(target=speak, daemon=True).start()

    def _send_chat(self) -> None:
        prompt = self.chat_input.get("1.0", "end").strip()
        if not prompt or self.busy:
            return
        self.chat_input.delete("1.0", "end")
        self._append_chat("You", prompt, "you")
        self.history.append({"role": "user", "content": prompt})
        self._start_worker("chat", self._chat_worker)

    def _chat_worker(self) -> None:
        try:
            env = self._credentials()
            reply = request_chat(self.history[-24:], env=env)
            self.events.put(("chat_ok", reply))
        except Exception as exc:  # noqa: BLE001
            self.events.put(("error", str(exc)))

    def _run_agent(self) -> None:
        task = self.task_input.get("1.0", "end").strip()
        if not task or self.busy:
            return
        task_id = self.task_queue.enqueue("browser", {"task": task})
        self.cancel_event = threading.Event()
        self.active_task_id = task_id
        self._write(self.agent_output, f"\n> TASK: {task}\nQueued as {task_id}. Starting visible browser session...\n")
        self._start_worker("agent", lambda: self._agent_worker(task_id, task))

    def _cancel_task(self) -> None:
        if self.cancel_event is not None:
            self.cancel_event.set()
            if self.active_task_id:
                self.task_queue.cancel(self.active_task_id)
            self.status.configure(text="Cancellation requested • stopping at the next safe checkpoint")
            self._write(self.activity_output, "Cancellation requested by user.\n")

    def _agent_worker(self, task_id: str, task: str) -> None:
        try:
            claimed = self.task_queue.claim(task_id)
            if not claimed or claimed["id"] != task_id:
                raise RuntimeError("Task queue could not claim the newly queued task.")
            env = self._credentials()
            result = run_browser_task(task, max_steps=8, env=env, cancel_event=self.cancel_event)
            self.task_queue.finish(task_id, result)
            self.events.put(("agent_ok", result))
        except Exception as exc:  # noqa: BLE001
            self.task_queue.fail(task_id, str(exc))
            self.events.put(("error", str(exc)))

    def _start_worker(self, label: str, target) -> None:
        self.busy = True
        self.status.configure(text=f"{label.title()} running • bounded execution")
        self._write(self.activity_output, f"Started {label} task.\n")
        threading.Thread(target=target, daemon=True).start()

    def _drain_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind != "voice_status":
                    self.busy = False
                if kind == "chat_ok":
                    self.history.append({"role": "assistant", "content": payload})
                    self._append_chat("LOOP", payload, "loop")
                    self._speak_reply(payload)
                    self.status.configure(text="Response received • Ready")
                elif kind == "voice_input_ok":
                    self.chat_input.insert("end", payload)
                    self.chat_input.focus_set()
                    self.status.configure(text="Voice transcript ready • review it and press Send")
                elif kind == "voice_status":
                    self.status.configure(text=payload)
                elif kind == "agent_ok":
                    rendered = json.dumps(payload, indent=2, ensure_ascii=False)
                    self._write(self.agent_output, rendered + "\n")
                    self._write(self.activity_output, "Browser task finished. See Browser Agent for the full report.\n")
                    self.status.configure(text=f"Browser task finished • completed={payload.get('completed')}")
                elif kind == "project_ok":
                    rendered = json.dumps(payload, indent=2, ensure_ascii=False)
                    self._write(self.project_output_log, rendered + "\n")
                    self._write(self.activity_output, "Project generation finished with static verification.\n")
                    self.status.configure(text=f"Project generated • files={payload.get('file_count')}")
                elif kind == "improve_ok":
                    rendered = json.dumps(payload, indent=2, ensure_ascii=False)
                    self._write(self.improve_output, rendered + "\n")
                    self._write(self.activity_output, "Self-improvement proposal cycle finished in a disposable worktree.\n")
                    self.status.configure(text="Self-improvement cycle finished • review proposal")
                else:
                    self._append_chat("LOOP", f"Task stopped: {payload}", "system")
                    self._write(self.agent_output, f"\nSTOPPED: {payload}\n")
                    self._write(self.activity_output, f"Stopped safely: {payload}\n")
                    self.status.configure(text="Task stopped • Check configuration or task")
        except queue.Empty:
            pass
        self.root.after(120, self._drain_events)

    def _append_chat(self, who: str, content: str, tag: str) -> None:
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", f"{who}\n", tag)
        self.chat_log.insert("end", content + "\n\n", "body")
        self.chat_log.see("end")
        self.chat_log.configure(state="disabled")

    @staticmethod
    def _write(widget: tk.Text, content: str) -> None:
        widget.configure(state="normal")
        widget.insert("end", content)
        widget.see("end")
        widget.configure(state="disabled")

    def _new_chat(self) -> None:
        self.history.clear()
        self.chat_log.configure(state="normal")
        self.chat_log.delete("1.0", "end")
        self.chat_log.insert("end", "LOOP AI\n", "loop")
        self.chat_log.insert("end", "New conversation. What are we working on?\n\n", "body")
        self.chat_log.configure(state="disabled")
        self._show_page("chat")

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    LoopDesktop().run()


if __name__ == "__main__":
    main()
