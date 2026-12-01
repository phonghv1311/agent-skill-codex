"""Run local security checks or package explicitly selected context."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import stat
import subprocess
import sys


HERE = Path(__file__).resolve().parent
REGISTRY = HERE.parent / "references" / "registry.json"
sys.path.insert(0, str(HERE.parents[1] / "ai-os-context" / "scripts"))
from secret_patterns import PATTERNS, first_match


STATES = {"CANDIDATE", "REVIEW_REQUIRED", "APPROVED", "INSTALLED", "DISABLED", "BLOCKED"}
REQUIRED_GATES = {"source", "license", "integrity", "advisories", "dependencies", "permissions", "platform"}
REJECT = {".git", ".codex", ".ssh", ".aws", ".gnupg", ".venv", "node_modules", "__pycache__", "dist", "build"}
MAX_FILE = 512 * 1024
MAX_SCAN = 32 * 1024 * 1024
MAX_FILES = 1_000
DATA_EXT = {".md", ".txt", ".rst", ".log"}
INSTRUCTION_NAMES = {"agents.md", "agents.override.md", "skill.md"}
SENSITIVE = re.compile(
    r"(?i)(?:^\.env(?:$|\.)|^id_(?:rsa|ecdsa|ed25519)$|^credentials(?:\.|$)|^auth\.json$|"
    r"^\.(?:npmrc|pypirc|netrc|git-credentials)$|^cookies(?:\..*)?$|\.k(?:ey|dbx)$|\.p(?:em|fx|12)$)"
)


class Refused(ValueError):
    pass


def registry_data(path=REGISTRY):
    value = json.loads(path.read_bytes())
    if value.get("schema") != 1:
        raise Refused("Unrecognized registry schema.")
    names = set()
    for entry in value["candidates"]:
        name = entry["name"].lower()
        if (
            name in names or entry["state"] not in STATES or entry["profile"] not in value["profiles"]
            or set(entry["gates"]) != REQUIRED_GATES
            or any(status not in {"PASS", "UNKNOWN", "FAIL"} for status in entry["gates"].values())
            or type(entry["approved"]) is not bool or type(entry["installed"]) is not bool
            or entry["approved"] != (entry["state"] in {"APPROVED", "INSTALLED"})
            or entry["installed"] != (entry["state"] == "INSTALLED")
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", entry["name"])
            or entry["source"] != "https://github.com/" + entry["name"]
        ):
            raise Refused("Invalid or duplicate integration registry entry.")
        names.add(name)
    return value


def approval(entry):
    blockers = [name for name in sorted(REQUIRED_GATES) if entry["gates"].get(name) != "PASS"]
    if entry.get("state") not in {"APPROVED", "INSTALLED"} or not entry.get("approved"):
        blockers.append("explicit approval")
    if not entry.get("version") or not re.fullmatch(r"[0-9a-f]{64}", entry.get("sha256") or ""):
        blockers.append("version or artifact hash")
    score = entry.get("trust_score")
    if type(score) not in {int, float} or not math.isfinite(score) or not 70 <= score <= 100:
        blockers.append("minimum evidence score")
    if any(item.get("severity") == "critical" and item.get("applicable") is not False
           and item.get("status") != "resolved" for item in entry["security_findings"]):
        blockers.append("unresolved applicable critical finding")
    blocked_kinds = {"malware", "credential-theft", "unauthorized-transfer", "privilege",
                     "security-bypass", "incompatible-license", "unverified-owner"}
    if any(item.get("kind") in blocked_kinds and item.get("status") != "resolved"
           for item in entry["security_findings"]):
        blockers.append("unresolved mandatory safety gate")
    return {"status": "BLOCKED" if blockers else "REVIEW_RECORD_VALID", "blockers": blockers}


def artifact_matches(root, name, expected):
    path = checked(root / relative(name))
    if not path.is_file() or path.stat().st_size > 512 * 1024 * 1024:
        raise Refused("Use a regular artifact file up to 512 MiB.")
    hasher = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest() == expected


def checked(path):
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if part.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise Refused("Links and reparse points are outside this operation's scope.")
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise Refused("Only regular files and directories are supported.")
    return path


def workspace(path):
    if not path.is_absolute() or ".." in path.parts or path.parent == path:
        raise Refused("Use an absolute project directory.")
    checked(path)
    if not path.is_dir() or path == Path.home() or any(part.lower() in REJECT for part in path.parts):
        raise Refused("Select a specific workspace directory.")
    return path


def relative(value):
    path = Path(value)
    windows = PureWindowsPath(value)
    if (path.is_absolute() or windows.anchor or ".." in (*path.parts, *windows.parts)
            or not path.parts or any(
                ":" in part or part.lower() in REJECT or PureWindowsPath(part).is_reserved()
                for part in windows.parts
            )):
        raise Refused("Use relative paths inside the selected workspace.")
    return path


def display(path):
    name = path.as_posix()
    return "[filename redacted]" if first_match(name) else name


def read_text(path):
    checked(path)
    if not path.is_file():
        raise Refused("Only files are supported.")
    with path.open("rb") as handle:
        data = handle.read(MAX_FILE + 1)
    if len(data) > MAX_FILE or b"\x00" in data:
        raise Refused("File exceeds the text limit or contains binary data.")
    return data.decode("utf-8-sig")


def pack(root, names, references):
    if not names or len(names) > 50:
        raise Refused("Select between 1 and 50 files.")
    segments = []
    byte_count = 0
    for value in names:
        path = relative(value)
        if any(SENSITIVE.search(part) for part in path.parts) or first_match(path.as_posix()):
            raise Refused("Context packaging refused a sensitive filename.")
        text = read_text(root / path)
        if first_match(text):
            raise Refused(f"Context packaging refused a suspect credential in {display(path)}.")
        byte_count += len(text.encode("utf-8"))
        if byte_count > 2 * MAX_FILE:
            raise Refused("Selected context exceeds the 1 MiB limit.")
        category = "reference" if (
            references and path.suffix.lower() in DATA_EXT and path.name.lower() not in INSTRUCTION_NAMES
        ) else "protected"
        segments.append({"category": category, "path": path.as_posix(), "text": text})
    return segments


def walk(root):
    for base, directories, files in os.walk(root, followlinks=False):
        base = Path(base)
        directories[:] = sorted(
            name for name in directories if name.lower() not in REJECT
            and not (base / name).is_symlink()
            and not getattr((base / name).lstat(), "st_file_attributes", 0) & 0x400
        )
        yield from (base.joinpath(name).relative_to(root) for name in sorted(files))


def git(root, args, *, limit=MAX_FILE):
    tool = shutil.which("git")
    if not tool:
        raise Refused("Git is not available.")
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR") if key in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    cmd = [tool, "--no-optional-locks", "--no-replace-objects", "--no-pager",
           "-c", "core.fsmonitor=false", "-C", str(root), "--git-dir=.git", "--work-tree=.", *args]
    result = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=15)
    if len(result.stdout) > limit or result.returncode:
        raise Refused("Git output exceeded the limit or Git could not read the index.")
    return result.stdout


def staged_names(root):
    directory = checked(root / ".git")
    if not directory.is_dir() or (directory / "objects" / "info" / "alternates").exists():
        raise Refused("Staged scanning requires a local Git directory without alternate object stores.")
    for part in ("HEAD", "index", "objects", "objects/info", "objects/pack"):
        if (directory / part).exists() or (directory / part).is_symlink():
            checked(directory / part)
    for config in (directory / "config", directory / "config.worktree"):
        if config.exists() and re.search(r"(?im)^\s*\[include", read_text(config)):
            raise Refused("Review Git configuration includes before staged scanning.")
    data = git(root, ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z",
                      "--no-ext-diff", "--no-textconv", "--"])
    return (relative(value) for value in data.decode("utf-8").split("\0") if value)


def scan(root, names=(), staged=False):
    found, skipped = [], 0
    bytes_seen = 0
    inspected = 0
    paths = staged_names(root) if staged else (relative(path) for path in names) if names else walk(root)
    for index, path in enumerate(paths, 1):
        if index > MAX_FILES or bytes_seen > MAX_SCAN:
            skipped += 1
            break
        if SENSITIVE.search(path.name) and path.name.lower() not in {".env.example", ".env.sample", ".env.template"}:
            found.append({"rule": "sensitive-filename", "path": display(path), "line": None,
                          "severity": "high", "confidence": "file-name", "status": "review"})
            continue
        try:
            if staged:
                index_file = ":" + path.as_posix()
                if int(git(root, ["cat-file", "-s", index_file], limit=32)) > MAX_FILE:
                    raise Refused("Staged file exceeds the text limit.")
                data = git(root, ["cat-file", "blob", index_file])
                if b"\0" in data:
                    raise Refused("Binary file.")
                text = data.decode("utf-8-sig")
            else:
                text = read_text(root / path)
        except (ValueError, OSError, subprocess.SubprocessError):
            skipped += 1
            continue
        bytes_seen += len(text.encode("utf-8"))
        inspected += 1
        for line, value in enumerate(text.splitlines(), 1):
            for rule, pattern in PATTERNS.items():
                if pattern.search(value):
                    found.append({"rule": rule, "path": display(path), "line": line, "severity": "high",
                                  "confidence": "pattern", "status": "review"})
    return {"status": "FINDINGS" if found else "INCOMPLETE" if skipped else "NO_MATCHES",
            "files_scanned": inspected, "skipped_or_limit": skipped, "findings": found}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gate = commands.add_parser("gate")
    gate.add_argument("integration")
    gate.add_argument("--workspace", type=Path)
    gate.add_argument("--artifact", help="Verify the hash of an existing local artifact by relative path.")
    commands.add_parser("profiles")
    for name in ("scan-secrets", "pack-context"):
        command = commands.add_parser(name)
        command.add_argument("--workspace", type=Path, required=True)
        command.add_argument("--path", action="append", default=[])
        if name == "scan-secrets":
            command.add_argument("--staged", action="store_true")
        else:
            command.add_argument("--references", action="store_true")
    args = parser.parse_args()
    code = 0
    try:
        if args.command == "profiles":
            registry = registry_data()
            result = {name: {**profile, "candidate_tools": [entry["name"] for entry in registry["candidates"]
                                                              if entry["profile"] == name]}
                      for name, profile in registry["profiles"].items()}
        elif args.command == "gate":
            if bool(args.artifact) != bool(args.workspace):
                raise Refused("Artifact checks require both --artifact and --workspace.")
            registry = registry_data()
            entry = next((item for item in registry["candidates"] if item["name"].lower() == args.integration.lower()), None)
            result = approval(entry) if entry else {"status": "BLOCKED", "blockers": ["not registered"]}
            if args.artifact and result["status"] != "BLOCKED":
                if artifact_matches(workspace(args.workspace), args.artifact, entry["sha256"]):
                    result["artifact_integrity"] = "MATCH"
                else:
                    result = {"status": "BLOCKED", "blockers": ["artifact SHA-256 mismatch"]}
            code = 1 if result["status"] == "BLOCKED" else 0
        elif args.command == "pack-context":
            result = pack(workspace(args.workspace), args.path, args.references)
        else:
            if args.staged and args.path:
                raise Refused("Choose staged content or explicit working-tree paths.")
            result = scan(workspace(args.workspace), args.path, args.staged)
            code = 1 if result["findings"] else 2 if result["skipped_or_limit"] else 0
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    except Refused as error:
        print(f"AI-OS security: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, AttributeError, KeyError, TypeError, subprocess.SubprocessError):
        print("AI-OS security: unable to complete the operation.", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    raise SystemExit(main())
