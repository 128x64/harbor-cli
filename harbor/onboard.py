"""Guided setup ("onboarding") for Harbor CLI, modelled on `openclaw onboard`: a security note, QuickStart or Manual setup,
model and connection check, default mode, update policy, then a closing summary. It runs right after installation and on the
first interactive start. Re-run any time with `harbor --onboard`.

Nothing is written until the final step; Esc or Ctrl+C at any question cancels without changes."""
from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path

from . import VERSION
from .util import app_dir, getenv

HOME = Path.home() / ".harbor"
CONFIG = HOME / "config.json"
MARKER = HOME / "onboarded.json"
NIM_BASE = "https://integrate.api.nvidia.com/v1"
NIM_DEFAULT_MODEL = "nvidia/nemotron-3-super-120b-a12b"
MODES = [("manual", "Manual", "recommended: you approve every edit and command"),
         ("accept", "Accept edits", "file edits automatic, commands still ask"),
         ("plan", "Plan", "read-only: the agent proposes, you decide"),
         ("auto", "Autonomous", "works until the task is done and verified")]
UPDATES = [("auto", "Automatic", "recommended: install new versions on start"),
           ("ask", "Ask me", "show the installer and let me choose"),
           ("off", "Off", "never check GitHub")]


def done_before() -> bool:
    return MARKER.is_file()


def first_run(interactive: bool) -> bool:
    return interactive and not done_before() and not getenv("NO_ONBOARD") and not getenv("NO_ONBOARD_ONCE")


def _load() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(cfg: dict) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    try:
        os.chmod(CONFIG, 0o600)
    except OSError:
        pass


def detect() -> dict:
    from .backends import find_llama_server, find_local_model
    from .gitfinder import find_git
    from .ollama import OllamaClient
    from .providers import find_key
    cl = OllamaClient("")
    up = cl.is_up(1.0)
    return {"app_dir": app_dir(), "gguf": find_local_model([app_dir()]), "llama_server": find_llama_server([app_dir()]),
            "nim_key": bool(find_key("nim", _load())), "ollama": up, "ollama_models": cl.list_models() if up else [],
            "git": bool(find_git())}


def _nim_check(key: str, base: str, timeout: float) -> tuple:
    from .client import NIMClient, NIMError
    client = NIMClient(key, base)
    client.timeout = timeout
    try:
        ids = client.list_models()
        return True, "connected - %d models available" % len(ids)
    except NIMError as e:
        return False, "not reachable yet (%s)" % e.message[:90]


def _line_reader(lines):
    """Non-terminal fallback: each typed line becomes key events (text, then Enter)."""
    class R:
        def __init__(self):
            self.q = []

        def read(self, poll=None):
            if not self.q:
                if poll is None:
                    raise_eof = True
                try:
                    line = next(lines)
                except StopIteration:
                    raise EOFError
                self.q = [("char", c) for c in line.rstrip("\n")] + [("key", "enter")]
                return self.q.pop(0)
            return self.q.pop(0)
    return R()


def run_wizard(reader=None, out=None, nim_base: str = NIM_BASE, timeout: float = 8.0, det: dict | None = None,
               rng: random.Random | None = None, size=None, quick: bool | None = None) -> dict:
    """Run the guided setup. Returns the saved configuration, or {} when cancelled."""
    from . import onboard_ui as U
    if reader is None:
        from .term import KeyReader, RawMode
        reader = KeyReader()
        raw = RawMode()
    else:
        raw = None
    out = out or sys.stdout
    det = det or detect()
    cfg = _load()
    eng = U.Engine(reader, out=out, size=size, rng=rng, title="Harbor CLI onboarding")
    if raw:
        raw.__enter__()
    try:
        eng.note("Security", [
            "Harbor CLI is a coding agent. It can read files, edit them and run commands on this computer, and it sends your",
            "requests to the model provider you choose.",
            "Only continue if you trust the project folder you run it in and the provider you connect to.",
            "Keep API keys private: they are stored in ~/.harbor/config.json, readable only by you."])
        if not eng.ask(U.Confirm("I understand. Continue?", initial=True, yes="Yes, continue", no="No, exit")):
            eng.finish([eng.rail(), U.gray(U.GL["end"]) + "  " + U.bold("Setup cancelled. Nothing was changed.")])
            return {}

        mode_choice = eng.ask(U.Select("Setup mode", [
            ("quick", "QuickStart", "recommended: sensible defaults, only the essentials"),
            ("manual", "Manual", "answer every question")], 0))
        quick = mode_choice == "quick" if quick is None else quick

        # ---- model / provider --------------------------------------------------------------
        default_prov = "gguf" if det["gguf"] else "ollama" if det["ollama"] else "nim"
        hints = {"nim": "key found" if det["nim_key"] else "free key from build.nvidia.com",
                 "ollama": "running" if det["ollama"] else "not running",
                 "gguf": ("found %s" % det["gguf"].name) if det["gguf"] else "no model.gguf next to the program",
                 "provider": "OpenAI, OpenRouter, Groq, Gemini, LM Studio ...", "later": "run harbor --onboard again"}
        provider = eng.ask(U.Select("Model / provider", [
            ("nim", "NVIDIA NIM", hints["nim"]), ("ollama", "Ollama", hints["ollama"]),
            ("gguf", "Model file (model.gguf)", hints["gguf"]), ("provider", "Another provider", hints["provider"]),
            ("later", "Skip for now", hints["later"])], ["nim", "ollama", "gguf", "provider", "later"].index(default_prov)))

        if provider == "nim":
            if det["nim_key"] and eng.ask(U.Confirm("NVIDIA key already found. Use it?", initial=True)):
                key = ""
            else:
                key = eng.ask(U.Password("Paste your NVIDIA API key", placeholder="nvapi-...",
                                         validate=lambda s: None if (len(s.strip()) >= 8 or not s.strip()) else "that looks too short"))
            if key.strip():
                cfg["api_key"] = key.strip()
            cfg.pop("provider", None)
            cfg["backend"] = "nim"
            cfg["model"] = cfg.get("model") or NIM_DEFAULT_MODEL
            usable = cfg.get("api_key") or os.environ.get("NVIDIA_API_KEY") or os.environ.get("NIM_API_KEY")
            if usable:
                ok, msg = eng.ask(U.Spinner("Checking the connection", lambda: _nim_check(usable, nim_base, timeout),
                                            lambda v: [("✓ " if v[0] else "! ") + v[1]]))
                eng.entries[-1][1] = eng.line(U.green(U.GL["ok"]) + " " + msg) if ok else eng.line(U.red(U.GL["err"]) + " " + msg)
        elif provider == "ollama":
            cfg["backend"] = "ollama"
            if not det["ollama"]:
                eng.note("Ollama is not running", ["Install it from https://ollama.com, then run:  ollama pull qwen2.5-coder:7b",
                                                   "Harbor CLI uses it as soon as it is running."])
            elif det["ollama_models"]:
                opts = [(m, m, "") for m in det["ollama_models"]]
                cfg["ollama_model"] = eng.ask(U.Select("Ollama model", opts, 0))
            else:
                eng.note("No Ollama models yet", ["Run:  ollama pull qwen2.5-coder:7b"])
        elif provider == "gguf":
            cfg["backend"] = "auto"
            if det["gguf"]:
                eng.note("Model file found", ["%s" % det["gguf"], "It is loaded into memory before your first message."])
            else:
                eng.note("Put your model file here", ["%s" % det["app_dir"], "Name it model.gguf (or put it in a models folder there).",
                                                      "GGUF models are on huggingface.co."])
            if not det["llama_server"]:
                eng.note("llama-server", ["Place llama-server.exe (github.com/ggml-org/llama.cpp/releases) next to the program,",
                                          "or run:  pip install llama-cpp-python"])
        elif provider == "provider":
            from .providers import PROVIDERS, find_key, provider_info
            names = [n for n in PROVIDERS if n not in ("nim", "custom")]
            name = eng.ask(U.Select("Which provider?", [(n, PROVIDERS[n][0], "") for n in names], 0))
            info = provider_info(name)
            cfg["provider"], cfg["backend"] = name, "auto"
            if info["needs_key"]:
                key = eng.ask(U.Password("API key for %s" % info["label"], validate=lambda s: None))
                if key.strip():
                    cfg.setdefault("keys", {})[name] = key.strip()
            if not quick or not info["model"]:
                model = eng.ask(U.Text("Model name", placeholder=info["model"] or "required", initial=""))
                cfg["model"] = model.strip() or info["model"]
            elif info["model"]:
                cfg["model"] = info["model"]
        else:
            cfg["backend"] = "auto"

        # ---- behaviour -----------------------------------------------------------------------
        if quick:
            cfg["default_mode"] = cfg.get("default_mode", "manual")
            cfg["auto_update"] = cfg.get("auto_update", "auto")
        else:
            cfg["default_mode"] = eng.ask(U.Select("Default mode", [(m, lbl, h) for m, lbl, h in MODES], 0))
            cfg["auto_update"] = eng.ask(U.Select("Updates", [(m, lbl, h) for m, lbl, h in UPDATES], 0))

        # ---- save ---------------------------------------------------------------------------
        def save():
            _save(cfg)
            HOME.mkdir(parents=True, exist_ok=True)
            MARKER.write_text(json.dumps({"version": VERSION, "time": time.time(), "backend": cfg.get("backend", "auto")}), encoding="utf-8")
            return True
        eng.ask(U.Spinner("Saving your setup", save, lambda v: ["saved to " + str(CONFIG)]))

        eng.finish([eng.rail(), U.gray(U.GL["end"]) + "  " + U.bold("Onboarding complete") + U.gray("  -  Harbor CLI %s is ready" % VERSION)])
        out.write("\r\n")
        out.write("   %s   harbor            start a session in any project folder\r\n" % U.accent("›"))
        out.write("   %s   harbor --onboard  change these answers\r\n" % U.accent("›"))
        out.write("   %s   harbor --doctor   check the installation\r\n" % U.accent("›"))
        out.write("   %s  %s  ·  mode %s  ·  updates %s\r\n\r\n" % (
            U.gray("setup:"), (cfg.get("provider") or cfg.get("backend", "auto")), cfg.get("default_mode"), cfg.get("auto_update")))
        out.flush()
        return cfg
    except (U.Cancel, KeyboardInterrupt, EOFError):
        try:
            eng.finish([eng.rail(), U.gray(U.GL["end"]) + "  " + U.bold("Setup cancelled. Nothing was changed.")])
        except Exception:
            pass
        return {}
    finally:
        eng.close()
        if raw:
            raw.__exit__(None, None, None)
