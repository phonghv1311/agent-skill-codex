# AI-OS 2.0 security workflows

## What runs locally

CORE ships eight first-party skills and the standard-library security helpers. SECURITY adds an instruction skill and a public metadata collector. CONTEXT, DEVELOP, WORK and CONTENT are tool review groupings. A profile selection keeps existing native functionality and applies no third-party installs.

The [integration registry](../skills/ai-os-guardian/references/registry.json) holds candidate states, scoring weights, release observations, required approval gates, and review evidence. The package installer uses the first-party skill allowlist in that registry. It refuses extra skill directories. Existing host skills and plugins remain governed by the host's settings. AI-OS applies its own registry only to its package.

## Local checks

Run from the package directory in PowerShell. Use the authorized project directory for the scan. The staged form reads Git index blobs and refuses linked Git worktrees and external Git config includes. Git must already be available.

```powershell
$project = (Resolve-Path .).Path
$guardian = '.\skills\ai-os-guardian\scripts\security_gate.py'
python -B $guardian profiles
python -B $guardian scan-secrets --workspace $project --path README.md
python -B $guardian scan-secrets --workspace 'C:\path\to\git-project' --staged
python -B $guardian pack-context --workspace $project --path README.md
python -B $guardian gate gitleaks/gitleaks
```

Exit codes for the local scan are 0 for no matches, 1 for findings, and 2 for an incomplete or refused check. It emits file and line numbers, rule, severity, confidence and review status. It never emits matching values. Files are limited by size, encoding, count and overall scan budget. A no-match result has that limited scope.

Context packaging accepts explicit relative files and rejects traversal, symlinks, reparse points, sensitive filenames and recognized credential patterns. It emits JSON to stdout and preserves text and line endings. Use `--references` to mark eligible documents as reference material. Lossy transforms require their separate opt-in. Keep the generated JSON local unless the user explicitly approves a destination. The packager performs no upload.

Gitleaks, OSV-Scanner and Semgrep are candidates for, respectively, a release secret scan, dependency advisories, and risk-based static analysis. AI-OS provides read-only gate and verification commands. Any eventual third-party runner must use the host's real sandbox, scoped permissions and explicit user approval. A release checksum seen in GitHub metadata is a record to compare with the chosen download. It does not verify downloaded bytes.

## Repository audit and approval

```powershell
$audit = '.\skills\ai-os-repo-audit\scripts\repo_audit.py'
python -B $audit score .\security\github-audit.json
python -B $audit collect --repo gitleaks/gitleaks
```

Only `collect` and `scorecards` call the network. They send public repository identifiers to GitHub and OpenSSF over HTTPS. Use `collect --all` for the full inventory and `--github-only` to omit OpenSSF. They do not read project files, require tokens, run upstream code, or modify your profile. See the [dated audit](../security/repository-audit.md).

To review an exact version, record each gate's evidence and assess the findings against the requested use. The scorer supports an optional per-category `manual_review` record on a snapshot entry. Each record needs a `fraction` from 0 to 1, `version`, `verified_at`, and a nonempty list of `evidence`. The registry approval is a distinct, reviewed change. Record the exact source, version, artifact SHA-256, permission and installation scope, rollback method, and signed/checksum provenance where available. A valid approval record never initiates download or execution. For an approved record, use `gate OWNER/REPO --workspace ROOT --artifact RELATIVE_FILE` to compare bytes already on disk.

Use Codex's approval mechanisms to enforce the actual runtime boundary. The AI-OS instructions and CLI gates cannot sandbox a process. Initiate private data access or transport only within the user's authorized scope, and prefer native Codex tools where sufficient. Local checks and packaging run on the machine. Verify the host's model environment separately for any task that requires on-device inference. No global credentials, registry keys, PATH or shell profile settings are required by AI-OS.

## Profiles, upgrades and rollback

When `--profile` is omitted on upgrade, the previous selection is retained. Choose `--profile CORE` to remove the managed optional skill. To add SECURITY, run `upgrade --profile SECURITY --dry-run`, then review the plan before applying. Keep the printed transaction ID for `rollback --transaction ID`. Use `recover --apply` after an interrupted operation.
