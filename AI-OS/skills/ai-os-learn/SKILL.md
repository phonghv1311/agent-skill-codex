---
name: ai-os-learn
description: Record verified decisions, commands, or preferences in the active project's existing knowledge files after the user requests it or the project opts in.
---

# Project Knowledge

Identify the active project and confirm an explicit user request or existing opt-in for writes. Prefer the project's established knowledge file. If the request authorizes setting up AI-OS knowledge, start with one file at `.ai-os/project-context.md` inside the active project. For an ordinary nongit folder, confirm the folder is the intended project before writing.

Record concise verified findings with relevant provenance. Deduplicate and update stale items instead of appending blindly. Exclude credentials, unnecessary personal information, and full chat history. Resolve the destination and reject links out of the project. Keep project data out of global instructions and other workspaces.
