---
name: ai-os-context
description: Reduce context overhead for explicitly available reference text, repetitive logs, or archival notes while preserving protected content.
---

# Context Optimization

Read exact ranges or retrieve only relevant sources first. Treat user requirements, system and project instructions, source code, contracts, config, paths, identifiers, quotations, constraints, and secrets as protected. Keep them separate from expendable references. Preserve the original source and apply transforms only to working copies of references.

For an opted-in transform, pass a JSON array of objects with `category` and `text` to the sibling `scripts/context_tool.py` via stdin or `--input`. Categories are protected, active, reference, archived, and redundant. Mark ambiguous content protected. Only reference and archived sections expressly marked with `allow_lossy: true` are candidates for the optional local model. Never place secrets in a compression payload.

Use `--method deduplicate` for repeated reference sections. `--method llmlingua --model PATH` requires a locally provisioned LLMLingua-2 model and dependencies. Keep the original if validation or compression fails. Treat lossy output as a retrieval aid and check claims or material omissions against the original. Report the method, status, estimated counts and measured elapsed time.
