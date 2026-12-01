# YouTube profiles

Use these profiles when explicitly requested or configured by the active project. Use the intended channel's actual rules if they differ from the profile.

## Japanese audio stories

Default audience for this profile is Japanese viewers aged 45–80. Use natural Japanese and prioritize fast comprehension. Generate only requested title, thumbnail copy, description, hashtags, tags, opening hook, CTA placements, or narration. For the channel profile, validate the title at 100 characters including any requested appended hashtag. When exactly one hashtag is requested in the title, append one and still keep separate hashtag and tag outputs as requested. Keep a prominent final thumbnail line or distinct compositions across concepts when the brief calls for them. Respect the specified aspect ratio and source thumbnail wording.

## Korean audio stories

Use natural Korean for the story genre and audience. Use consistently localized relationships, honorifics, currency, and names. Validate the title, thumbnail, description, hashtags, and tags against the original story and the brief.

## TSV and script delivery

When asked for an Excel-compatible TSV file, use a consistent column schema and use CSV-library quoting with a tab delimiter to preserve tabs, quotes, and embedded newlines. UTF-8 with BOM is useful for Windows Excel. Re-read the file with a TSV parser and compare the cell values. For paste-only rows, keep cells on one line unless the user requests verbatim multiline items, in which case provide a file or separate copyable blocks. Keep TTS narration clean and put production notes outside the spoken script. Use the sibling `scripts/content_check.py` for mechanical title, hashtag and TSV validation when useful.
