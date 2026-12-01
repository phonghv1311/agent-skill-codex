---
name: ai-os-content
description: Create, edit, translate, or localize audience-facing content, including stories, platform copy, thumbnail text, and narration scripts.
---

# Content Production

Establish the requested language, audience, channel, and output format. Extract the source facts that govern characters, relationships, chronology, numbers, and any content that must remain verbatim. Preserve original line breaks and characters where requested. Distinguish source material from original creative additions.

Use natural phrasing in the target locale. Apply platform requirements and audience profiles only if selected for the task. For Japanese or Korean YouTube audio stories, or requested TSV, see [YouTube profiles](references/youtube.md). Use the source text and story vocabulary for Chinese-to-Japanese or Japanese-to-Korean thumbnail localization and keep line correspondence where practical.

For audio, subtitles, OCR or media work, identify the authorized input and review local tool availability before invoking a converter or download. Check the generated text against source cues. Use the sibling `scripts/content_check.py srt FILE` to check sequence, timings, overlap and nonempty cues in a UTF-8 SubRip file.

Verify titles and thumbnails against the story, then verify language quality, continuity, format, and requested constraints. Return complete, copyable deliverables. Report media generation only if a compatible tool actually produced it.
