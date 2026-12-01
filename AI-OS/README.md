# AI-OS 2.1 for Codex

AI-OS exposes four reusable Codex workflows from one local user profile. CORE includes eight first-party skills, including the security guardian and auto-ui-ux-designer. The optional SECURITY profile adds the repository audit skill. The global guidance routes tasks by intent, uses proportional effort, and defers to applicable repository guidance. The Python installer supports placement, upgrades, journaled rollback, and removal.

## Requirements and support

- Python 3.10 or newer. The core package uses only the standard library.
- A Codex client that reads per-user guidance and local Agent Skills.
- Windows and PowerShell were tested with Python 3.12.10 and Codex CLI 0.171.0-alpha.13.2. macOS, Linux, Desktop UI, and IDE extensions were not exercised in this delivery.
- Git is required for the repository integration tests. AI-OS also works in ordinary folders during normal use.

## Installation

Run from this package directory in PowerShell:

```powershell
python -B .\ai_os.py validate
python -B .\ai_os.py install --dry-run
python -B .\ai_os.py install --apply
python -B .\ai_os.py doctor
```

Review the paths and planned edits before using `--apply`. The installer resolves `CODEX_HOME` or uses the OS user’s `.codex` directory. On Windows it places skills in `CODEX_HOME/skills`, the location observed in the installed CLI. On non-Windows systems it defaults to the documented `~/.agents/skills`. To use a different supported location, pass an absolute `--skills-root`. If needed, use `--codex-home` and pass the same paths to each lifecycle command.

An active nonempty `AGENTS.override.md` takes precedence over the base file. If it is already active, review `install --dry-run --allow-override` before using `install --apply --allow-override`. The installer adds a managed block and backs up the original. It does not edit native Codex configuration.

Start a new Codex session in the folder where you want to work. The CLI can show the actual assembled guidance and skill catalog without a model call. From the target folder, run:

```powershell
codex debug prompt-input "Summarize the current instructions." | Select-String -SimpleMatch 'AI-OS workflow defaults','- ai-os-dev:'
```

The command reports model-visible input and may include project instructions. Avoid sharing the full output from a real project.

Select the SECURITY profile to add public repository auditing. For an installed copy, use `upgrade` in place of `install`.

```powershell
python -B .\ai_os.py install --profile SECURITY --dry-run
```

Profiles CONTEXT, DEVELOP, WORK, and CONTENT group candidate tools in the registry. The existing first-party workflows ship with CORE. Repository audit/profile selection never installs candidate tools, starts a service, or enables an MCP server. See [AI-OS 2.0 security workflows](docs/SECURITY-2.md).

## Use

| Workflow | Example |
| --- | --- |
| AUTO | Build a small tool that previews an Excel-compatible TSV. |
| Vibe Coding | `$ai-os-vibe FAST. Prototype a read-only TSV previewer.` |
| Development | `$ai-os-dev DEEP. Trace the date parser regression and verify the original repro.` |
| Work | `$ai-os-work Reconcile the data and produce a one-page report with sources.` |
| Content | `$ai-os-content Use the Japanese YouTube profile for the attached story.` |
| Context | `$ai-os-context Deduplicate these noncritical references. Preserve all requirements.` |
| UI and UX | `$auto-ui-ux-designer Build an accessible job monitor with run and cancel controls.` |
| Project knowledge | `$ai-os-learn Save the verified test command in this project's knowledge file.` |

Use the client's skill picker if available. Normal language requests also work. FAST, STANDARD, and DEEP are workflow preferences, distinct from model reasoning settings. COMPACT is the default response profile. Request NORMAL or ULTRA_COMPACT for an individual task if needed.

The installed guidance sets global defaults. Add personal global preferences outside the marked AI-OS block so upgrades can preserve them. Put durable project preferences, such as test commands or an opt-in content profile, in the project's existing `AGENTS.md`. Project setup is optional. For a project that wants a knowledge file, ask explicitly in that project's session.

AUTO, VIBE_CODE, and DEVELOP load the UI skill for interfaces and frontend changes. It chooses the design, implements the main journey, and uses available browser tools for responsive and visual verification. Small UI changes reuse existing tokens and components. The [UI engine guide](docs/UI-UX-VI.md) includes usage, upstream status, and recorded QA.

## Update, remove, or recover

Run `upgrade --dry-run`, then `upgrade --apply` with `ai_os.py` from the new source package. Run `uninstall --dry-run`, then `uninstall --apply` to remove owned files and the managed block. Use the same path overrides as installation.

The installed copy at `CODEX_HOME/ai-os/ai_os.py` supports doctor, uninstall, and recover after the source is moved. If an operation is interrupted, run `recover --apply` against the same profile. For conflicts, inspect the named file and keep the backups in `CODEX_HOME/ai-os/backups`. The installer refuses to overwrite an edited managed block or file.

Save the transaction ID printed on apply. To reverse a completed change, run `rollback --transaction ID --dry-run`, then repeat with `--apply` for the same profile. Rollback verifies current fingerprints and backup bytes before making changes. It stops if files recorded in the transaction have since been edited.

## Optional local context compression

Deduplication runs on the standard library. The LLMLingua-2 adapter requires a separately provisioned model, tokenizer cache, and optional Python dependencies. See [Context and security](docs/SECURITY.md) for instructions and limits.

## Verification

```powershell
python -B -m unittest discover -s .\tests -v
$env:AI_OS_NATIVE = '1'
python -B -m unittest discover -s .\tests -v
python -B .\tests\benchmark.py
```

The native suite uses disposable Git and Codex directories. The explicit invocation check uses a nonprivileged loopback server that returns a fixed response and requires local TCP access. See the [Vietnamese quick start](docs/QUICKSTART-VI.md), [upstream inventory](docs/UPSTREAMS.md), [repository audit](security/repository-audit.md), and [benchmark](docs/BENCHMARK.md).
