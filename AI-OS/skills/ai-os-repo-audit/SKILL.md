---
name: ai-os-repo-audit
description: Assess a public GitHub repository for a proposed AI-OS integration. Collect repository evidence, calculate a provisional score, and identify missing approval gates.
---

# Repository and dependency audit

Begin with the specific tool and feature needed. Use the bundled repository registry and `scripts/repo_audit.py collect --repo OWNER/REPO` to refresh a registered candidate's public metadata. Use `--all` only when the full inventory is in scope. The collector retrieves canonical owner, stars, forks, latest release, last push, and published OpenSSF results when available. Use `--github-only` if the request limits collection to GitHub. Collection never runs repository code.

Check any proposed exact version separately. Review source ownership, license terms, dependency graph, known advisories and their applicability, release authenticity, test workflows, Windows and Codex fit, installer behavior, requested privileges, and network or telemetry flows. A GitHub account and popularity metrics are partial evidence. A missing result stays unverified.

Run `score SNAPSHOT` locally and report evidence dates, actual metrics, point contributions, unresolved gates, and a review decision. A provisional score cannot grant approval. Use the guardian's review policy before proceeding with execution.
