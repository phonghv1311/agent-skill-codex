"""Validate content titles, TSV files, and SubRip subtitles."""

import argparse
import csv
import json
from pathlib import Path
import re
import sys


HASHTAG = re.compile(r"(?<![#＃])(?:#|＃)\w+")
STAMP = r"(\d{2}):([0-5]\d):([0-5]\d),(\d{3})"
INTERVAL = re.compile(STAMP + r"[ \t]+-->[ \t]+" + STAMP)


def check_title(title, max_chars=100, hashtag_count=None):
    errors = []
    if not title or "\n" in title or "\r" in title:
        errors.append("Title must contain one nonempty line.")
    if len(title) > max_chars:
        errors.append(f"Title has {len(title)} code points, above the limit of {max_chars}.")
    actual = len(HASHTAG.findall(title))
    if hashtag_count is not None and actual != hashtag_count:
        errors.append(f"Title contains {actual} hashtags, expected {hashtag_count}.")
    if hashtag_count == 1 and not re.search(r"(?:#|＃)\w+$", title.rstrip()):
        errors.append("Expected the hashtag at the end of the title.")
    return errors


def check_tsv(path, columns=None, expected=None):
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file, delimiter="\t", strict=True))
    if not rows or not rows[0]:
        return ["Empty TSV."]
    width = columns if columns is not None else len(rows[0])
    errors = [f"Record {index} has {len(row)} columns, expected {width}."
              for index, row in enumerate(rows, 1) if len(row) != width]
    if expected is not None and rows != expected:
        errors.append("Parsed cells differ from the expected cells.")
    return errors


def check_srt(path, allow_overlap=False):
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text:
        return ["Empty subtitle file."]
    previous = -1
    errors = []
    for number, block in enumerate(re.split(r"\n[ \t]*\n+", text), 1):
        lines = block.splitlines()
        match = INTERVAL.fullmatch(lines[1].strip()) if len(lines) >= 2 else None
        if not lines or lines[0].strip() != str(number):
            errors.append(f"Cue {number} has an incorrect sequence number.")
        if len(lines) < 3 or not any(line.strip() for line in lines[2:]):
            errors.append(f"Cue {number} is empty.")
        if match is None:
            errors.append(f"Cue {number} has an invalid timing line.")
            continue
        parts = tuple(map(int, match.groups()))
        start, end = (sum(value * scale for value, scale in zip(parts[offset:offset + 4], (3600000, 60000, 1000, 1)))
                      for offset in (0, 4))
        if start >= end:
            errors.append(f"Cue {number} must end after it starts.")
        if start < previous and not allow_overlap:
            errors.append(f"Cue {number} overlaps or precedes an earlier cue.")
        previous = max(previous, end)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    title = commands.add_parser("title")
    title.add_argument("text")
    title.add_argument("--max-chars", type=int, default=100)
    title.add_argument("--hashtags", type=int)
    tsv = commands.add_parser("tsv")
    tsv.add_argument("file", type=Path)
    tsv.add_argument("--columns", type=int)
    tsv.add_argument("--expected", type=Path, help="JSON array of expected rows.")
    srt = commands.add_parser("srt")
    srt.add_argument("file", type=Path)
    srt.add_argument("--allow-overlap", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "title":
            if args.max_chars < 1 or (args.hashtags is not None and args.hashtags < 0):
                parser.error("Use a positive title limit and a nonnegative hashtag count.")
            errors = check_title(args.text, args.max_chars, args.hashtags)
        elif args.command == "tsv":
            if args.columns is not None and args.columns < 1:
                parser.error("Use a positive column count.")
            expected = json.loads(args.expected.read_bytes()) if args.expected else None
            errors = check_tsv(args.file, args.columns, expected)
        else:
            errors = check_srt(args.file, args.allow_overlap)
    except (OSError, UnicodeError, csv.Error, ValueError):
        print("Could not read or parse the requested input.", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("PASS")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
