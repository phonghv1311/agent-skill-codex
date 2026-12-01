"""Install or inspect the per-user AI-OS package."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
import tempfile
from uuid import uuid4


SOURCE = Path(__file__).absolute().parent
BEGIN = b"<!-- AI-OS managed guidance: begin -->"
END = b"<!-- AI-OS managed guidance: end -->"
BOM = b"\xef\xbb\xbf"
GUIDANCE = ("AGENTS.override.md", "AGENTS.md")
SKILL_NAME = re.compile(r"(?:ai-os-[a-z0-9]+(?:-[a-z0-9]+)*|auto-ui-ux-designer)")
DIGEST = re.compile(r"[0-9a-f]{64}")
SCHEMA = 1
VERSION = "2.1"
PROFILES = ("CORE", "SECURITY", "CONTEXT", "DEVELOP", "WORK", "CONTENT")
BUNDLED_REGISTRY = Path("skills/ai-os-guardian/references/registry.json")


class Conflict(Exception):
    """The existing installation needs attention before it can be modified."""


def checked(path):
    """Reject linked paths, Windows reparse points and special files."""
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise Conflict(f"Linked or redirected path: {item}")
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
            raise Conflict(f"Unsupported file type: {item}")
    return path


def read(path):
    try:
        return checked(path).read_bytes()
    except FileNotFoundError:
        return None


def digest(data):
    return None if data is None else sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def json_read(data):
    try:
        return json.loads(data)
    except (ValueError, UnicodeError, TypeError) as error:
        raise Conflict("AI-OS state contains invalid JSON.") from error


def write(path, data):
    checked(path)
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode if path.exists() else None
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staged = Path(temp.name)
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            temp.close()
            staged.unlink()
            raise
    try:
        if mode is not None:
            staged.chmod(stat.S_IMODE(mode))
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


@dataclass(frozen=True)
class Profile:
    codex: Path
    skills: Path

    @property
    def state(self):
        return self.codex / "ai-os"

    def target(self, key):
        if key in GUIDANCE:
            return self.codex / key
        if key in {"state/manifest.json", "state/ai_os.py"}:
            return self.state / key.split("/")[1]
        parts = key.split("/")
        if (
            len(parts) >= 3
            and parts[0] == "skills"
            and len(parts[1]) <= 64
            and SKILL_NAME.fullmatch(parts[1])
            and all(re.fullmatch(r"[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*", part) for part in parts[2:])
            and all(not PureWindowsPath(part).is_reserved() for part in parts[2:])
        ):
            return self.skills.joinpath(*parts[1:])
        raise Conflict("State contains an invalid managed path.")

    def active_guidance(self):
        for name in GUIDANCE:
            if (read(self.target(name)) or b"").removeprefix(BOM).strip():
                return name
        return "AGENTS.md"


def profile(args):
    home = Path.home()
    codex = Path(args.codex_home or os.environ.get("CODEX_HOME") or home / ".codex")
    default_skills = codex / "skills" if os.name == "nt" else home / ".agents" / "skills"
    skills = Path(args.skills_root or default_skills)
    for root in (codex, skills):
        if not root.is_absolute() or root == root.parent or ".." in root.parts:
            raise Conflict("Use absolute, non-root profile directories without traversal.")
        checked(root)
        if root.exists() and not root.is_dir():
            raise Conflict(f"Profile destination is not a directory: {root}")
        if args.command in {"install", "upgrade"} and (
            root.is_relative_to(SOURCE) or SOURCE.is_relative_to(root)
        ):
            raise Conflict("The destination overlaps the installer source.")
    if codex.is_relative_to(skills) or (skills.is_relative_to(codex) and skills != codex / "skills"):
        raise Conflict("The skill root must be separate or exactly CODEX_HOME/skills.")
    return Profile(codex, skills)


def skill_metadata(data):
    try:
        header = data.decode("utf-8").splitlines()
        end = header.index("---", 1)
        values = dict(line.split(": ", 1) for line in header[1:end])
        name, desc = values["name"], values["description"]
        if (
            header[0] != "---" or end != 3 or not SKILL_NAME.fullmatch(name)
            or len(name) > 64 or not desc.strip() or len(desc) > 1024
            or not any(line.strip() for line in header[end + 1:])
        ):
            raise ValueError
        return name
    except (ValueError, KeyError, IndexError) as error:
        raise Conflict("Invalid AI-OS skill metadata or empty instructions.") from error


def package(profiles=("CORE",)):
    guidance = read(SOURCE / "global" / "AGENTS.md")
    if not guidance or not guidance.strip() or BEGIN in guidance or END in guidance:
        raise Conflict("Use the complete AI-OS source package for install or upgrade.")
    registry = json_read(read(SOURCE / BUNDLED_REGISTRY))
    defined = registry.get("profiles") if isinstance(registry, dict) else None
    if (
        not isinstance(defined, dict) or registry.get("schema") != 1
        or set(defined) != set(PROFILES)
        or any(
            not isinstance(record, dict) or not isinstance(record.get("skills"), list)
            or any(not isinstance(name, str) or not SKILL_NAME.fullmatch(name) for name in record["skills"])
            for record in defined.values()
        )
    ):
        raise Conflict("Missing or invalid bundled skill registry.")
    approved = {name for record in defined.values() for name in record["skills"]}
    names = {name for profile_name in profiles for name in defined[profile_name]["skills"]}
    content = {"state/ai_os.py": read(SOURCE / "ai_os.py")}
    discovered = set()
    for folder in sorted((SOURCE / "skills").iterdir()):
        checked(folder)
        data = read(folder / "SKILL.md")
        if data is None or skill_metadata(data) != folder.name or folder.name not in approved:
            raise Conflict(f"Invalid or unregistered skill directory: {folder.name}")
        discovered.add(folder.name)
        if folder.name not in names:
            continue
        for path in sorted(folder.rglob("*")):
            checked(path)
            if path.is_file() and "__pycache__" not in path.parts:
                content[path.relative_to(SOURCE).as_posix()] = path.read_bytes()
    if discovered != approved or not {"ai-os-vibe", "ai-os-dev", "ai-os-work", "ai-os-content",
                                      "ai-os-guardian", "ai-os-context", "ai-os-learn",
                                      "auto-ui-ux-designer"} <= names:
        raise Conflict("The required workflow skills are missing.")
    return guidance, content, names


def parse_manifest(destination, data):
    if data is None:
        return None
    value = json_read(data)
    if (
        not isinstance(value, dict) or value.get("schema") != SCHEMA
        or value.get("skills_root") != str(destination.skills)
        or value.get("guidance") not in GUIDANCE
        or not isinstance(value.get("files"), dict)
        or not isinstance(value.get("block"), str) or not DIGEST.fullmatch(value["block"])
        or not isinstance(value.get("created_guidance"), bool)
        or value.get("separator") not in {"", "\n", "\r\n"}
        or "state/ai_os.py" not in value["files"]
        or not isinstance(value.get("profiles", ["CORE"]), list)
        or any(name not in PROFILES for name in value.get("profiles", ["CORE"]))
        or "CORE" not in value.get("profiles", ["CORE"])
    ):
        raise Conflict("Manifest does not match the selected profile or schema.")
    for key, fingerprint in value["files"].items():
        destination.target(key)
        if key in (*GUIDANCE, "state/manifest.json") or not isinstance(fingerprint, str) or not DIGEST.fullmatch(fingerprint):
            raise Conflict("Manifest contains an invalid file entry.")
    return value


def split_guidance(data, expected):
    data = data or b""
    try:
        data.decode("utf-8-sig")
    except UnicodeError as error:
        raise Conflict("Global guidance must use UTF-8.") from error
    if expected is None and BEGIN not in data and END not in data:
        return data, b"", b""
    if data.count(BEGIN) != 1 or data.count(END) != 1:
        raise Conflict("Global guidance has missing or duplicate AI-OS markers.")
    start = data.index(BEGIN)
    end = data.index(END) + len(END)
    if data[end:end + 2] == b"\r\n":
        end += 2
    elif data[end:end + 1] == b"\n":
        end += 1
    if end <= start or digest(data[start:end]) != expected:
        raise Conflict("The managed guidance block was edited or lacks a matching manifest.")
    return data[:start], data[start:end], data[end:]


def lock_path(destination):
    return checked(destination.state / "profile.lock")


@contextmanager
def exclusive(destination):
    destination.state.mkdir(parents=True, exist_ok=True)
    with lock_path(destination).open("ab+") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            lock = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            lock = lambda: fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            lock()
        except OSError as error:
            raise Conflict("An AI-OS profile operation is already running.") from error
        yield


def changed_files(destination, manifest):
    for key, fingerprint in manifest["files"].items():
        data = read(destination.target(key))
        if data is not None and digest(data) != fingerprint:
            raise Conflict(f"Managed file was edited: {key}")
        yield key, data


def check_skill_collisions(destination, names, managed):
    for name in names - managed:
        folder = checked(destination.skills / name)
        if folder.exists():
            raise Conflict(f"Existing skill directory: {name}")
    if not destination.skills.exists():
        return
    # Match the declared name even when an existing skill's folder uses another name.
    for directory, children, files in os.walk(destination.skills, followlinks=False):
        current = Path(directory)
        children[:] = [
            child for child in children
            if not (current == destination.skills and child in managed)
            and not child.startswith(".")
            and not (current / child).is_symlink()
            and not getattr((current / child).lstat(), "st_file_attributes", 0) & 0x400
        ]
        if "SKILL.md" in files and not (current / "SKILL.md").is_symlink():
            data = read(current / "SKILL.md")
            frontmatter = re.match(rb"^(?:\xef\xbb\xbf)?---\r?\n(.*?)\r?\n---[ \t]*\r?$", data or b"", re.M | re.S)
            if frontmatter:
                declared = re.search(rb"^name\s*:\s*['\"]?([a-z0-9]+(?:-[a-z0-9]+)*)['\"]?\s*(?:#.*)?$", frontmatter[1], re.M)
                if declared and declared[1].decode() in names:
                    raise Conflict(f"Existing skill declares the same name: {declared[1].decode()}")


def plan(destination, command, allow_override=False, requested_profiles=None):
    manifest_data = read(destination.target("state/manifest.json"))
    manifest = parse_manifest(destination, manifest_data)
    if command == "uninstall" and not manifest:
        return {}
    if command == "upgrade" and not manifest:
        raise Conflict("No installation to upgrade. Run install.")
    active = destination.active_guidance()
    name = manifest["guidance"] if manifest else active
    current = read(destination.target(name))
    prefix, old_block, suffix = split_guidance(current, manifest["block"] if manifest else None)
    existing = dict(changed_files(destination, manifest)) if manifest else {}
    if command == "uninstall":
        separator = manifest["separator"].encode()
        if separator and prefix.endswith(separator):
            prefix = prefix[:-len(separator)]
        remaining = prefix + suffix
        new_guidance = None if manifest["created_guidance"] and not remaining else remaining
        return {
            **{key: (data, None) for key, data in existing.items()},
            name: (current, new_guidance),
            "state/manifest.json": (manifest_data, None),
        }
    if active != name:
        raise Conflict(f"{active} now shadows the installed guidance in {name}.")
    if name == GUIDANCE[0] and not manifest and not allow_override:
        raise Conflict("An active override needs a targeted merge. Review the dry run with --allow-override.")
    profiles = sorted({"CORE", *(requested_profiles if requested_profiles is not None
                                 else manifest.get("profiles", []) if manifest else [])})
    guidance, content, names = package(profiles)
    managed_dirs = {key.split("/")[1] for key in existing if key.startswith("skills/")}
    check_skill_collisions(destination, names, managed_dirs)
    for key in content:
        if key not in existing and read(destination.target(key)) is not None:
            raise Conflict(f"Unmanaged destination already exists: {key}")
    newline = b"\r\n" if b"\r\n" in (current or b"") else b"\n"
    body = guidance.strip().replace(b"\r\n", b"\n").replace(b"\n", newline)
    block = newline.join((BEGIN, body, END, b""))
    separator = b""
    if not old_block and prefix.removeprefix(BOM) and not prefix.endswith(b"\n"):
        separator = newline
    info = {
        "schema": SCHEMA,
        "package_version": VERSION,
        "guidance": name,
        "skills_root": str(destination.skills),
        "profiles": profiles,
        "block": digest(block),
        "created_guidance": manifest["created_guidance"] if manifest else current is None,
        "separator": manifest["separator"] if manifest else separator.decode(),
        "files": {key: digest(data) for key, data in content.items()},
    }
    return {
        **{key: (data, content.get(key)) for key, data in existing.items()},
        **{key: (None, data) for key, data in content.items() if key not in existing},
        name: (current, prefix + separator + block + suffix),
        "state/manifest.json": (manifest_data, json_bytes(info)),
    }


def remove_empty_skill_dirs(destination, keys):
    for key in keys:
        if not key.startswith("skills/"):
            continue
        folder = destination.target(key).parent
        while folder != destination.skills:
            try:
                checked(folder).rmdir()
            except OSError:
                break
            folder = folder.parent


def pending(destination):
    return destination.state / "pending.json"


def restore_plan(destination, record, expected_id=None):
    if (
        not isinstance(record, dict) or not isinstance(record.get("id"), str)
        or not re.fullmatch(r"[0-9a-f]{32}", record["id"])
        or (expected_id is not None and record["id"] != expected_id)
        or record.get("skills_root") != str(destination.skills)
        or not isinstance(record.get("changes"), list)
    ):
        raise Conflict("Invalid recovery journal.")
    backup = destination.state / "backups" / record["id"]
    restore = {}
    for index, entry in enumerate(record["changes"]):
        if (
            not isinstance(entry, list) or len(entry) != 3 or not isinstance(entry[0], str)
            or any(value is not None and (not isinstance(value, str) or not DIGEST.fullmatch(value))
                   for value in entry[1:])
        ):
            raise Conflict("Invalid recovery journal entry.")
        key, before, after = entry
        path = destination.target(key)
        data = read(path)
        if expected_id is None and digest(data) == before:
            continue
        if digest(data) != after:
            raise Conflict(f"Recovery found subsequent edits in {key}. Backups remain in {backup}.")
        original = None if before is None else read(backup / f"{index}.before")
        if digest(original) != before:
            raise Conflict(f"Recovery backup is missing or damaged: {backup}")
        restore[key] = (data, original)
    return restore


def recover(destination):
    journal = read(pending(destination))
    if journal is None:
        return
    restore = restore_plan(destination, json_read(journal))
    for key, (_, data) in reversed(restore.items()):
        write(destination.target(key), data)
    pending(destination).unlink()
    remove_empty_skill_dirs(destination, [key for key, (_, data) in restore.items() if data is None])


def rollback_plan(destination, transaction_id):
    if not re.fullmatch(r"[0-9a-f]{32}", transaction_id):
        raise Conflict("Invalid transaction ID.")
    record = read(destination.state / "backups" / transaction_id / "index.json")
    if record is None:
        raise Conflict("Transaction backup was not found for this profile.")
    return restore_plan(destination, json_read(record), transaction_id)


def transaction(destination, changes):
    record = {"id": uuid4().hex, "skills_root": str(destination.skills), "changes": []}
    backup = destination.state / "backups" / record["id"]
    for key, (old, _) in changes.items():
        if read(destination.target(key)) != old:
            raise Conflict(f"A file changed during planning: {key}")
    for index, (key, (old, new)) in enumerate(changes.items()):
        if old is not None:
            write(backup / f"{index}.before", old)
        record["changes"].append((key, digest(old), digest(new)))
    write(backup / "index.json", json_bytes(record))
    write(pending(destination), json_bytes(record))
    try:
        for key, (old, new) in changes.items():
            path = destination.target(key)
            if read(path) != old:
                raise Conflict(f"A file changed during the operation: {key}")
            write(path, new)
    except (Exception, KeyboardInterrupt):
        recover(destination)
        raise
    pending(destination).unlink()
    remove_empty_skill_dirs(destination, [key for key, (_, data) in changes.items() if data is None])
    return record["id"]


def doctor(destination):
    manifest = parse_manifest(destination, read(destination.target("state/manifest.json")))
    active = destination.active_guidance()
    print(f"Active global guidance candidate: {destination.target(active)}")
    if read(pending(destination)) is not None:
        raise Conflict("A previous operation needs recovery.")
    if manifest is None:
        print("Managed install: absent. Codex runtime discovery is not checked by doctor.")
        return
    if active != manifest["guidance"]:
        raise Conflict("The active Codex file shadows managed guidance.")
    print("Managed profiles: " + ", ".join(manifest.get("profiles", ["CORE"])))
    split_guidance(read(destination.target(active)), manifest["block"])
    managed_skills = set()
    for key, data in changed_files(destination, manifest):
        if data is None:
            raise Conflict(f"Missing managed file: {key}")
        if key.startswith("skills/") and key.endswith("/SKILL.md"):
            name = skill_metadata(data)
            if name != key.split("/")[1]:
                raise Conflict(f"Unexpected skill name: {key}")
            managed_skills.add(name)
            print(f"Skill on disk: {name}")
    check_skill_collisions(destination, managed_skills, managed_skills)
    print("Managed install: healthy on disk. Use a fresh Codex session to verify discovery.")


def apply_command(destination, args):
    if args.command == "recover":
        recover(destination)
        print("Recovery check completed.")
        return
    if read(pending(destination)) is not None:
        raise Conflict("Run recover --apply for this profile before retrying.")
    plan_items = rollback_plan(destination, args.transaction) if args.command == "rollback" else plan(
        destination, args.command, args.allow_override, args.profile,
    )
    changes = {}
    for key, (old, new) in plan_items.items():
        if old != new:
            changes[key] = (old, new)
    for key, (old, new) in changes.items():
        change = "remove" if new is None else "create" if old is None else "update"
        print(f"{change}: {destination.target(key)}")
    if args.apply and changes:
        print("Transaction ID: " + transaction(destination, changes))
    print(f"{args.command}: {len(changes)} change(s) {'applied' if args.apply else 'planned (dry run)'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("command", choices=("install", "upgrade", "uninstall", "doctor", "validate", "recover", "rollback"))
    parser.add_argument("--codex-home", help="Override the active CODEX_HOME.")
    parser.add_argument("--skills-root", help="Override the user skill root.")
    parser.add_argument("--profile", action="append", choices=PROFILES, type=str.upper,
                        help="Select a profile for install or upgrade. CORE is always included.")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--dry-run", action="store_true", help="Show changes without writing (default).")
    operation.add_argument("--apply", action="store_true", help="Apply changes to the shown profile.")
    parser.add_argument("--allow-override", action="store_true", help="Allow merging into an active AGENTS.override.md.")
    parser.add_argument("--transaction", help="Transaction ID to roll back.")
    args = parser.parse_args(argv)
    if args.command == "recover" and not args.apply:
        parser.error("recover requires --apply")
    if args.profile and args.command not in {"install", "upgrade"}:
        parser.error("--profile applies to install or upgrade")
    if bool(args.transaction) != (args.command == "rollback"):
        parser.error("rollback requires --transaction")
    try:
        if args.command == "validate":
            _, content, names = package(PROFILES)
            for key, data in content.items():
                if key.endswith(".py"):
                    compile(data, key, "exec")
            print(f"Valid package: {len(names)} skills and {len(content)} files.")
            return 0
        destination = profile(args)
        print(f"Codex home: {destination.codex}\nUser skill root: {destination.skills}")
        if args.command == "doctor":
            doctor(destination)
        elif args.apply and (
            args.command not in {"uninstall", "recover", "rollback"} or checked(destination.state).exists()
        ):
            with exclusive(destination):
                apply_command(destination, args)
        else:
            apply_command(destination, args)
    except (Conflict, OSError, ValueError) as error:
        print(f"AI-OS: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
