<h1 align="center">Harbor CLI</h1>

<p align="center"><b>An agentic coding assistant for your terminal that works with any model.</b><br>
NVIDIA NIM &middot; Ollama &middot; a local GGUF file &middot; any OpenAI-compatible API</p>

<p align="center">
<a href="https://github.com/128x64/harbor-cli">github.com/128x64/harbor-cli</a>
</p>

---

Harbor CLI reads your project, edits files, runs commands, checks its own work and reports back - like the AI coding agents you
may know, but **you choose the model** and everything runs from a plain Python install: no Node, no Docker.

## Why Harbor CLI

- **Any model.** Free NVIDIA NIM models, a model running in Ollama, a `.gguf` file on your disk, or OpenAI, Anthropic (compat layer),
  Gemini, OpenRouter, Groq, Together, DeepSeek, Mistral, xAI, LM Studio, vLLM ... Tool calling works natively or, for models that
  lack it, through a built-in prompt-based protocol.
- **Agentic.** Plans with a todo list, calls tools in parallel, delegates to sub-agents, verifies with your tests, and has an
  autonomous mode that keeps going until the job is done.
- **In your control.** Manual, accept-edits, plan (read-only) and autonomous modes - always shown under the input box. Every edit and
  command can be reviewed, destructive commands always ask, and `/undo` reverts file edits.
- **Batteries included.** About 50 tools (files, PDF/Office reading, shell, git, web search, Python, SQLite, vision, browser), MCP
  servers (including the ones you set up in VS Code), custom sub-agents, skills, hooks and permission rules.
- **Keeps itself up to date.** On start it checks this repository and, if there is a newer version, installs it through a small
  installer window and restarts - with backups and automatic rollback. See [Automatic updates](#automatic-updates).
- **Windows, macOS and Linux.** Works with PowerShell, uses the git bundled with GitHub Desktop when Git itself is missing.

## What it looks like

```text
╭──────────────────────────────────────────────────────────────────────────╮
│ ✻ Welcome to Harbor CLI!  v3.4.0                                         │
│                                                                          │
│   /help for help, /status for your current setup                         │
│                                                                          │
│   cwd: ~/projects/my-app                                                 │
│   model: nvidia/nemotron-3-super-120b-a12b                               │
│   backend: NVIDIA NIM                                                    │
│   mode: MANUAL MODE  - shift+tab to switch                               │
│   tools: 49 active                                                       │
╰──────────────────────────────────────────────────────────────────────────╯

╭────────────────────────────────────────────────────────────────────────────────────────────╮
│ >                                                                                          │
╰────────────────────────────────────────────────────────────────────────────────────────────╯
  ⏵ manual mode (shift+tab to cycle)  ·  ? for shortcuts                    nemotron-3-super-120b-a12b · 2% ctx
```

An example session (illustrative):

```text
> add a --verbose flag to the CLI and make sure the tests still pass

● I'll look at how the arguments are parsed first.

● Search(parser.add_argument)
  ⎿  Found 12 matches

● Read(src/cli.py)
  ⎿  Read 180 lines

● Update(src/cli.py)
  ⎿  Updated src/cli.py with 4 additions and 0 removals
      41  +    parser.add_argument("-v", "--verbose", action="store_true",
      42  +                        help="print extra diagnostic output")

● Bash(python -m pytest -q)
  ⎿  42 passed in 1.9s

● Added `--verbose` (src/cli.py:41) and verified: all 42 tests pass.
```

## Install

You need **Python 3.9 or newer**. Get the code with `git clone https://github.com/128x64/harbor-cli` or download the ZIP from
the green **Code** button on GitHub.

**Windows**

1. Install Python from python.org and tick *Add python.exe to PATH*.
2. Open a terminal in the `harbor-cli` folder and run `install.bat`.
3. Start it from any project folder with `path\to\harbor-cli\harbor.bat` (add the folder to your `PATH` to just type `harbor`).

**macOS / Linux**

```bash
./install.sh
.venv/bin/python main.py          # run it from your project folder
```

Check your setup at any time with `harbor --doctor`.

### Choose a model

| You want | Do this |
|---|---|
| **A model on your machine (Ollama)** | `ollama pull qwen2.5-coder:7b`, then `harbor --backend ollama` |
| **A GGUF file** | Put `model.gguf` next to `main.py` and/or next to `harbor.exe` (plus `llama-server.exe` from the [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases)); it is used automatically |
| **OpenAI, OpenRouter, Groq, Gemini, LM Studio ...** | `harbor --provider openrouter` (key in `OPENROUTER_API_KEY`), `harbor --provider lmstudio`, ... |

Local models are loaded into memory at start-up, before you type your first message.

## Using it

Type what you want in plain English: *"find why the build fails and fix it"*, *"add tests for utils.py"*, *"explain how auth works"*.

| Key | Action |
|---|---|
| **Shift+Tab** / Ctrl+T | switch mode: manual, accept edits, plan, autonomous |
| Esc | interrupt the running response |
| `/` then Tab | commands (`/help`, `/model`, `/scan`, `/undo`, `/review`, `/commit`, `/update` ...) |
| `@` then Tab | mention a file |
| `!command` | run a shell command directly |

Useful flags: `--auto` (autonomous), `--plan` (read-only), `--yolo` (approve everything except destructive commands),
`--verify "pytest -q"` (a command that must pass before the task counts as done), `-p "task"` (one-shot, scriptable), `-c` (continue the last session).

## What it can do

- **Code:** read, search, edit, multi-edit; run shell commands and background processes; Python and SQLite; git (read-only commands run freely).
- **Documents and the web:** read PDF, Word, Excel, PowerPoint; Bing web search, page fetch, HTTP requests, downloads.
- **Senses:** look at images and screenshots with a vision model, OCR, clipboard, a headless browser (optional).
- **Teamwork:** research sub-agents in parallel, worker sub-agents, your own agents and skills.
- **Repo scanner:** `harbor --scan <folder | GitHub URL | owner/repo>` profiles a project - languages, entry points, dependencies, tests,
  CI, licence - and flags possible secrets (always redacted), risky code and missing basics. No model needed.
- **MCP:** uses the MCP servers from VS Code (`.vscode/mcp.json`), Claude Desktop, Cursor or `~/.harbor/mcp.json`. Servers started with
  `npx` need Node.js and `docker` ones need Docker; `uvx` / `python -m` servers work out of the box.

## Automatic updates

Every time Harbor CLI starts in an interactive terminal it looks at this repository ([`harbor/__init__.py`](harbor/__init__.py) on the
default branch). If the version there is newer than yours:

1. Harbor CLI stops and opens the **installer window** (a console installer if Tkinter or a display is missing).
2. The window shows the changelog and counts down; you can click **Not now** or **Skip this version**.
3. It downloads the new version, verifies it, backs up the old files, installs, runs a self-test, and **starts Harbor CLI again** with
   the same arguments.

What makes this safe:

- It talks to GitHub over HTTPS only, and the archive must contain Harbor CLI's own files and announce the version it carries.
- Archives are size-limited and checked for path tricks and symlinks. Nothing is executed except the self-test of the new version.
- Only Harbor CLI's files are replaced. Your models (`*.gguf`), `llama-server`, `.venv`, notes and settings are never touched.
- The old files are backed up to `~/.harbor/backups` (last three kept) and **restored automatically** if the self-test fails.
- Git clones and pip installs are never overwritten - you get a hint (`git pull`) instead. Scripts and CI runs (`-p`, `--scan`) never check.

Control it with `"auto_update": "auto" | "ask" | "off"` in `~/.harbor/config.json`, `HARBOR_NO_UPDATE=1`, or `--no-update-check`.
`harbor --check-update` shows the status, `harbor --update` (or `/update`) updates right now. Forks can point the updater at their own
repository with `"update_repo": "owner/repo"`; `"update_channel": "release"` follows GitHub Releases instead of the default branch.

## Configuration

`~/.harbor/config.json` (see [`examples/config.json`](examples/config.json)):

```json
{
  "backend": "auto",
  "model": "nvidia/nemotron-3-super-120b-a12b",
  "default_mode": "manual",
  "auto_update": "auto",
  "permissions": { "allow": ["shell(git status*)"], "deny": ["read_file(*.pem)"] }
}
```

Project instructions go in a `HARBOR.md` file in your repository; they are read at the start of every session.
More examples: [`examples/`](examples/) (custom agents, skills, tools, MCP config, hooks).

## Safety

Edits and commands ask first (a diff is shown); "don't ask again" is scoped to a command prefix and never covers chained commands.
Destructive-looking commands (`rm -rf /`, `git push --force`, `curl | sh`, `format C:` ...) always ask, even with `--yolo`. Plan mode exposes
read-only tools only. Project-level extensions (`.mcp.json`, `.harbor/tools`, agents, skills) load only after you trust the project once.
API keys are read from environment variables and never printed. Read [`harbor/updater.py`](harbor/updater.py) for exactly what the updater does.

## Project layout

```text
main.py            entry point (python main.py)
harbor/            the application (agent loop, tools, UI, backends, MCP, updater)
tests/             offline test suite with mock servers and a terminal emulator
examples/          sample config, agents, skills, tools, MCP config
install.bat|.sh    one-step installers        harbor.bat   Windows launcher
CHANGELOG.md       release notes (shown in the update window)
```

## Development

```bash
python tests/test_harbor.py        # fully offline
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Releases are pushed to the default branch: bump `VERSION` in `harbor/__init__.py`, add a section
to [CHANGELOG.md](CHANGELOG.md), and users get it the next time they start Harbor CLI.

## Status and limitations

- Tested on Linux with mock servers. The Windows-specific code (PowerShell runner, key handling, GitHub Desktop git lookup, installer
  window) is covered by simulated tests but has had less real-world use - please report problems.
- Quality depends on the model: large hosted models do very well; small local models need more guidance.
- Bing search works by reading Bing's result page and can break if Bing changes it.

## Guided setup (onboarding)

The setup screen opens with an animated ASCII scene that is different on every start and changes scene every 50 frames.
It walks you through a timeline of questions (security note, QuickStart or Manual, model, mode, updates) and ends with a summary.

The first time you install and start Harbor CLI, a guided setup runs by itself (`install.bat` / `install.sh` start it at the end
too). It takes about a minute:

1. **Model** - NVIDIA NIM (paste a free key, hidden), Ollama (it lists your installed models), a `model.gguf` file next to the
   program, another provider (OpenAI, OpenRouter, Groq, LM Studio ...), or decide later. The chosen model is checked right away.
2. **Default mode** - how much Harbor does without asking (manual is the recommended start).
3. **Updates** - automatic, ask me, or off.

Nothing is saved until the last answer, Ctrl+C cancels without changes, and the answers go to `~/.harbor/config.json`.
Run it again any time with `harbor --onboard`. Scripts (`-p`, `--scan`, ...) never start it.

## Standalone program (harbor.exe)

Harbor CLI can also be packaged as a single file that needs no Python on the target machine:

1. On Windows, run `build_exe.bat` (it creates the build tools in `.venv` and writes `dist\harbor.exe`).
2. Copy `harbor.exe` anywhere you like.
3. Put your model next to it: `model.gguf`, or a `models` folder containing `model.gguf`. Harbor CLI looks there first, wherever
   the `.exe` lives. For GGUF models place `llama-server.exe` next to it as well.
4. Double-click it, or run it from a project folder in a terminal. The guided setup runs on the first start.

Packaged copies are not updated in place; download a newer `harbor.exe` from the repository's Releases page.

## Requirements

- Python 3.9+ (3.12 is what the project is tested with most)
- Windows 10/11, macOS or Linux; a terminal that supports colours (Windows Terminal, VS Code, macOS Terminal, GNOME Terminal)
- Optional: Ollama, `llama-server`, Node.js or Docker only if you use MCP servers that need them

## FAQ

**Do I need to pay?** No. NVIDIA NIM has a free tier, and Ollama and local GGUF models are free to run.

**Will it change my files without asking?** Not in the default *manual* mode: every edit and command shows a diff or command and waits for you.

**Can it break my project?** It works in your folder and can be reverted in-session with `/undo`. Commit before big tasks, and use plan mode to see its intent first.

**Where are my settings and sessions stored?** In `~/.harbor/` (Windows: `%USERPROFILE%\.harbor\`). Nothing is sent anywhere except to the model provider you configured.

**Does it send my code to the cloud?** Only if you choose a hosted provider. Ollama, LM Studio and `model.gguf` keep everything on your machine.

## Checklist

### Done
- [x] Guided setup (onboarding) that runs right after install and on the first start, re-runnable with `harbor --onboard`
- [x] Standalone build script (`build_exe.bat` / `build_exe.py`) with models found relative to the `.exe`
- [x] Agent loop with native and prompt-based tool calling
- [x] Hosted (NVIDIA NIM, OpenAI-compatible), Ollama and local GGUF backends
- [x] Manual, accept-edits, plan and autonomous modes, shown under the input box
- [x] About 50 built-in tools, MCP support (VS Code and Claude config files), sub-agents, skills, hooks
- [x] Repository scanner (`harbor --scan`) with redacted secret detection
- [x] Automatic self-update with backup, self-test and rollback
- [x] Offline test suite (155 tests) with a terminal emulator for UI checks
- [x] Rename from NimCode to Harbor CLI, with migration of old settings
- [x] `.env` files removed from examples, samples and tests; `.gitignore` keeps them out of commits

## Formerly NimCode

Harbor CLI used to be called NimCode. On first start your old settings are copied from `~/.nimcode` to `~/.harbor`; the old folder,
`.nimcode/` project folders, `NIMCODE.md` and `NIMCODE_*` variables keep working.

## License

See [LICENSE](https://github.com/128x64/harbor-cli/blob/main/LICENSE.md)
