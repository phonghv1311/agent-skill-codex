---
name: ai-os-dev
description: Modify, debug, review, or verify an existing codebase. Use for bugs, features, refactors, performance work, and releases.
---

# Development

Read the relevant project guidance and inspect existing changes. Trace the user-visible entry point and its callers before editing. Preserve public contracts and unrelated edits. Choose the smallest change that satisfies the acceptance criteria, including existing data and failure paths.

When changing visible UI, interactions, accessibility or responsive behavior, use `auto-ui-ux-designer` and preserve the existing components and tokens where they meet the brief.

For a difficult bug, reproduce it using an authorized, ordinary application path or a regression fixture and isolate the cause. For a complex plan, debugging or review task, reuse the applicable native Superpowers skill if offered by Codex. Otherwise, record the repro and hypotheses and change one relevant variable at a time. If the request calls for a fix, verify it under the original conditions and add a regression test when the repo requires it or existing checks would miss the behavior.

Run the project's applicable test, lint, type and build commands. Verify the requested behavior through its normal entry point. Review security and regression exposure proportionally. For review requests, rank actionable findings by impact and tie them to specific evidence. Report checks that passed, failed, were blocked, were skipped, or did not apply.
