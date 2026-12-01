# Context and security

## Profile boundaries

The installer touches the selected global guidance file, named AI-OS skill files, and the AI-OS state directory. It uses per-profile locking, path validation, same-directory atomic replacements, content fingerprints, backups, and an undo journal. It leaves unrelated user files alone and reports ownership or edit conflicts. Keep the profile directories under the intended OS account's control. The installer assumes other processes with access to that account are trusted.

Review the dry run before applying. It cannot observe all possible project-local or plugin skill name collisions. If the client shows a duplicate, use the exact picker entry or remove the unwanted copy after reviewing its source. A profile's doctor describes on-disk state. A fresh Codex session verifies runtime discovery.

Backups store affected files locally, including existing global guidance. Keep those files private. On uninstall, the installer leaves backups and the lock file available. If external edits occur during interrupted recovery, inspect the named backup and edited file before resolving the conflict.

## Context

Context handling is explicit and works on caller-supplied segments. Codex’s internal context is unchanged by the helper. Keep instructions, requirements, code being changed, signatures, exact identifiers, quotes, and anything ambiguous in protected segments. Keep credentials out of the entire payload and retain the original text separately.

```powershell
'[{"category":"protected","text":"Keep this exactly."},{"category":"reference","text":"Reference A"},{"category":"reference","text":"Reference A"}]' |
  python -B .\skills\ai-os-context\scripts\context_tool.py --method deduplicate
```

The output includes a byte-based token estimate, ratio, and measured latency. The default deduplicator removes exact repeated reference, archived, and redundant objects while preserving active and protected objects. `--method original` returns unmodified segments. If optional compression fails, the output contains the original with a failure reason and the process exits 1. Treat results as local working data.

## Optional LLMLingua-2

Provision optional dependencies in a separate environment after reviewing the package and the origin of the model weights. The adapter targets `llmlingua==0.2.2` and the upstream LLMLingua-2 models. Prepare a local model directory and a tiktoken `cl100k_base` cache in advance. The pinned library uses that encoding for estimates. The wrapper disables remote model code and requires local transformer files. It blocks tiktoken's fetch on a cache miss. A reviewed, trusted model directory is required.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install 'llmlingua==0.2.2'
.\.venv\Scripts\python.exe .\skills\ai-os-context\scripts\context_tool.py --input .\references.json --method llmlingua --threshold 8000 --rate 0.5 --model 'C:\path\to\local-model'
```

Use `allow_lossy: true` only on eligible reference or archived sections. Preserve protected sections separately. Check compressed claims against the source and retain the full text. The online package provisioning and real model inference commands were not executed during delivery.
