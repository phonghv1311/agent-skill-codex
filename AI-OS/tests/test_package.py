import csv
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT),
    str(ROOT / "skills" / "ai-os-content" / "scripts"),
    str(ROOT / "skills" / "ai-os-context" / "scripts"),
]
import ai_os
import content_check
import context_tool


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.destination = ai_os.Profile(root / "code", root / "user" / ".agents" / "skills")

    def cli(self, command, *flags, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ai_os.main([
                command, "--codex-home", str(self.destination.codex),
                "--skills-root", str(self.destination.skills), *flags,
            ])
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def test_dry_run_leaves_destinations_absent(self):
        self.assertIn("planned", self.cli("install"))
        self.assertFalse(self.destination.codex.exists())
        self.assertFalse(self.destination.skills.exists())

    def test_uninstall_and_recover_absent_profile_do_not_create_it(self):
        self.assertIn("0 change(s)", self.cli("uninstall", "--apply"))
        self.cli("recover", "--apply")
        self.assertFalse(self.destination.codex.exists())
        self.assertFalse(self.destination.skills.exists())

    def test_security_profile_is_opt_in_persisted_and_removable(self):
        audit = self.destination.skills / "ai-os-repo-audit" / "SKILL.md"
        self.cli("install", "--apply")
        self.assertFalse(audit.exists())
        self.cli("upgrade", "--profile", "security", "--apply")
        self.assertTrue(audit.exists())
        self.assertIn("0 change(s)", self.cli("install", "--apply"))
        self.assertIn("CORE, SECURITY", self.cli("doctor"))
        self.cli("upgrade", "--profile", "CORE", "--apply")
        self.assertFalse(audit.exists())
        self.assertTrue((self.destination.skills / "ai-os-context" / "SKILL.md").exists())

    def test_rollback_completed_upgrade_preserves_profile_and_checks_drift(self):
        self.cli("install", "--apply")
        output = self.cli("upgrade", "--profile", "SECURITY", "--apply")
        token = re.search(r"Transaction ID: ([a-f0-9]{32})", output)[1]
        audit = self.destination.skills / "ai-os-repo-audit" / "SKILL.md"
        original = audit.read_bytes()
        self.assertIn("planned", self.cli("rollback", "--transaction", token))
        audit.write_bytes(original + b"User edit")
        self.assertIn("subsequent edits", self.cli("rollback", "--transaction", token, "--apply", expected=1))
        audit.write_bytes(original)
        self.cli("rollback", "--transaction", token, "--apply")
        self.assertFalse(audit.exists())
        self.assertIn("Managed profiles: CORE", self.cli("doctor"))

    def test_version_one_manifest_without_profiles_can_upgrade(self):
        self.cli("install", "--apply")
        manifest = self.destination.state / "manifest.json"
        data = json.loads(manifest.read_bytes())
        del data["profiles"]
        manifest.write_bytes(ai_os.json_bytes(data))
        self.cli("upgrade", "--apply")
        self.assertEqual(json.loads(manifest.read_bytes())["profiles"], ["CORE"])

    def test_source_package_rejects_unregistered_skill(self):
        copy = Path(self.temp.name) / "unregistered-source"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__"))
        skill = copy / "skills" / "ai-os-extra" / "SKILL.md"
        skill.parent.mkdir()
        skill.write_text("---\nname: ai-os-extra\ndescription: Unapproved skill\n---\nTest.", encoding="utf-8")
        with patch.object(ai_os, "SOURCE", copy):
            self.assertIn("unregistered skill", self.cli("install", expected=1))

    def test_lifecycle_restores_existing_bom_and_preserves_foreign_files(self):
        guidance = self.destination.codex / "AGENTS.md"
        user_data = ai_os.BOM + b"User guidance\r\nFollow repo rules"
        self.destination.codex.mkdir()
        guidance.write_bytes(user_data)
        foreign_skill = self.destination.skills / "mine" / "SKILL.md"
        foreign_skill.parent.mkdir(parents=True)
        foreign_skill.write_bytes(b"---\nname: unrelated\ndescription: User file\n---\nInstructions")
        self.cli("install", "--apply")
        self.assertTrue(guidance.read_bytes().startswith(user_data + b"\r\n"))
        self.assertIn("0 change(s) applied", self.cli("install", "--apply"))
        self.assertIn("healthy on disk", self.cli("doctor"))
        self.assertIn(user_data, [p.read_bytes() for p in self.destination.state.rglob("*.before")])
        with guidance.open("ab") as handle:
            handle.write(b"\r\nLater note\r\n")
        self.cli("uninstall", "--apply")
        self.assertEqual(guidance.read_bytes(), user_data + b"\r\nLater note\r\n")
        self.assertTrue(foreign_skill.exists())
        self.assertFalse((self.destination.skills / "ai-os-vibe").exists())
        self.cli("install", "--apply")

    def test_upgrade_changes_only_managed_files_and_can_repeat(self):
        self.cli("install", "--apply")
        copy = Path(self.temp.name) / "upgrade-source"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__"))
        source_skill = copy / "skills" / "ai-os-dev" / "SKILL.md"
        source_skill.write_bytes(source_skill.read_bytes() + b"\nUpgrade note.\n")
        with patch.object(ai_os, "SOURCE", copy):
            self.cli("upgrade", "--apply")
            self.assertIn("0 change(s)", self.cli("upgrade", "--apply"))
        self.assertTrue((self.destination.skills / "ai-os-dev" / "SKILL.md").read_bytes().endswith(b"Upgrade note.\n"))
        self.cli("uninstall", "--apply")
        self.assertFalse((self.destination.codex / "AGENTS.md").exists())

    def test_active_override_and_shadowing(self):
        self.destination.codex.mkdir()
        override = self.destination.codex / "AGENTS.override.md"
        override.write_bytes(b"Temporary profile preference\n")
        self.assertIn("active override", self.cli("install", expected=1))
        self.cli("install", "--allow-override", "--apply")
        self.assertEqual(override.read_bytes().count(ai_os.BEGIN), 1)
        self.cli("uninstall", "--apply")
        self.assertEqual(override.read_bytes(), b"Temporary profile preference\n")
        override.write_bytes(b"\r\n")
        self.cli("install", "--apply")
        override.write_bytes(b"Now active\n")
        self.assertIn("shadows", self.cli("doctor", expected=1))
        self.cli("uninstall", "--apply")
        self.assertEqual(override.read_bytes(), b"Now active\n")

    def test_skill_collision_by_name_and_by_destination(self):
        collision = self.destination.skills / "custom-name"
        collision.mkdir(parents=True)
        (collision / "SKILL.md").write_bytes(b"---\r\nname: 'ai-os-work'\r\ndescription: Existing\r\n---\r\n")
        self.assertIn("same name", self.cli("install", expected=1))
        (collision / "SKILL.md").unlink()
        (self.destination.skills / "ai-os-content").mkdir()
        self.assertIn("Existing skill directory", self.cli("install", expected=1))

    def test_ui_skill_collision_outside_namespace_is_detected(self):
        folder = self.destination.skills / "custom-ui"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            "---\nname: auto-ui-ux-designer\ndescription: Existing\n---\nInstructions",
            encoding="utf-8",
        )
        self.assertIn("same name", self.cli("install", expected=1))

    def test_ui_skill_is_managed_through_install_and_uninstall(self):
        self.cli("install", "--apply")
        skill = self.destination.skills / "auto-ui-ux-designer"
        self.assertTrue((skill / "SKILL.md").exists())
        self.assertTrue((skill / "references" / "visual-qa.md").exists())
        self.cli("uninstall", "--apply")
        self.assertFalse(skill.exists())

    def test_conflicts_preserve_edited_files_and_omit_content_from_logs(self):
        self.cli("install", "--apply")
        guidance = self.destination.codex / "AGENTS.md"
        update = guidance.read_bytes().replace(b"DEFAULT", b"TEST-MARKER")
        guidance.write_bytes(update.replace(ai_os.BEGIN, ai_os.BEGIN + b" TEST-SECRET"))
        log = self.cli("uninstall", "--apply", expected=1)
        self.assertNotIn("TEST-SECRET", log)
        self.assertIn(b"TEST-SECRET", guidance.read_bytes())

    def test_uninstall_preserves_foreign_files_inside_managed_directory(self):
        self.cli("install", "--apply")
        extra = self.destination.skills / "ai-os-work" / "my-note.txt"
        extra.write_bytes(b"User data")
        self.cli("uninstall", "--apply")
        self.assertEqual(extra.read_bytes(), b"User data")
        self.assertFalse(extra.with_name("SKILL.md").exists())

    def test_recover_interrupted_install(self):
        original_write = ai_os.write
        first_skill = self.destination.skills / "ai-os-content" / "SKILL.md"

        def interrupted(path, data):
            original_write(path, data)
            if path == first_skill:
                raise SystemExit(99)

        with patch.object(ai_os, "write", interrupted), self.assertRaises(SystemExit):
            self.cli("install", "--apply")
        self.assertTrue(ai_os.pending(self.destination).exists())
        self.assertTrue(first_skill.exists())
        self.assertIn("recover", self.cli("install", expected=1))
        self.cli("recover", "--apply")
        self.assertFalse(first_skill.exists())
        self.cli("install", "--apply")

    def test_rollback_refuses_modified_file_before_writing(self):
        file = self.destination.codex / "AGENTS.md"
        file.parent.mkdir()
        file.write_bytes(b"New user edit")
        with self.assertRaisesRegex(ai_os.Conflict, "changed during planning"):
            ai_os.transaction(self.destination, {"AGENTS.md": (b"Old", b"New")})
        self.assertEqual(file.read_bytes(), b"New user edit")

    def test_manifest_tampering_rejects_traversal(self):
        self.cli("install", "--apply")
        manifest = self.destination.state / "manifest.json"
        data = json.loads(manifest.read_bytes())
        data["files"]["skills/ai-os-vibe/../../outside.md"] = "f" * 64
        manifest.write_bytes(ai_os.json_bytes(data))
        self.assertIn("invalid managed path", self.cli("uninstall", "--apply", expected=1))

    def test_invalid_skill_metadata_and_relative_profile(self):
        with self.assertRaises(ai_os.Conflict):
            ai_os.skill_metadata(b"---\nname: ai-os-demo\ndescription: \n---\n")
        self.destination = ai_os.Profile(Path("relative"), self.destination.skills)
        self.assertIn("Use absolute", self.cli("install", expected=1))

    def test_rejects_symlinks_when_supported(self):
        real = self.destination.skills
        real.mkdir(parents=True)
        link = real.with_name("alias")
        try:
            link.symlink_to(real, target_is_directory=True)
        except OSError as error:
            if os.name != "nt":
                self.skipTest(f"Creating a symlink is unavailable ({error.errno}).")
            # Windows junctions are reparse points and do not require Developer Mode.
            cmd = os.environ.get("COMSPEC", "cmd.exe")
            created = subprocess.run(
                [cmd, "/d", "/v:off", "/c", "mklink", "/j", str(link), str(real)],
                capture_output=True, timeout=10,
            )
            if created.returncode:
                self.skipTest(f"Creating a Windows reparse point is unavailable ({created.returncode}).")
        self.destination = ai_os.Profile(self.destination.codex, link)
        self.assertIn("Linked or redirected path", self.cli("install", expected=1))

    def test_windows_reparse_attribute_is_rejected(self):
        original_lstat = Path.lstat
        redirected = self.destination.skills

        def fixture(path):
            if path == redirected:
                return SimpleNamespace(st_mode=0o040755, st_file_attributes=0x400)
            return original_lstat(path)

        with patch.object(Path, "lstat", fixture), self.assertRaisesRegex(ai_os.Conflict, "redirected path"):
            ai_os.checked(redirected)


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.reference = {"category": "reference", "text": "Local reference paragraph. " * 10, "allow_lossy": True}
        self.protected = {"category": "protected", "text": "必須です\nChính xác.\r\n"}
        self.active = {"category": "active", "text": "Active request.", "allow_lossy": True}
        self.segments = [self.protected, self.reference, self.reference.copy(), self.active, self.protected.copy()]

    def test_deduplicate_keeps_category_order_and_protected_text(self):
        result = context_tool.optimize(self.segments)
        self.assertEqual(result["segments"], [self.protected, self.reference, self.active, self.protected])
        self.assertLess(result["metrics"]["output_to_original_ratio"], 1)

    def test_disabled_and_below_threshold(self):
        self.assertEqual(context_tool.optimize(self.segments, "original")["segments"], self.segments)
        result = context_tool.optimize(self.segments, "llmlingua")
        self.assertEqual(result["metrics"]["method"], "original")
        self.assertEqual(result["metrics"]["status"], "below threshold or no eligible segments")

    def test_missing_optional_model_returns_original(self):
        result = context_tool.optimize(self.segments, "llmlingua", threshold=0)
        self.assertEqual(result["segments"], self.segments)
        self.assertIn("compression failed", result["metrics"]["status"])

    def test_passes_only_eligible_category_indexes(self):
        with patch.object(context_tool, "compress_local", return_value=self.segments) as compress:
            context_tool.optimize(self.segments, "llmlingua", threshold=0)
        self.assertEqual(compress.call_args.args[1], [1, 2])

    def test_validation_refuses_invalid_settings_and_credentials(self):
        for data in ([{"category": [], "text": "value"}], [{"category": "reference", "text": "TEST_API_KEY=placeholder"}]):
            with self.assertRaises(ValueError):
                context_tool.optimize(data)
        with self.assertRaises(ValueError):
            context_tool.optimize(self.segments, rate=2)


class ContentTests(unittest.TestCase):
    def test_subrip_timings_and_nonempty_cues(self):
        valid = "1\n00:00:00,000 --> 00:00:02,000\n原文\n\n2\n00:00:02,000 --> 00:00:04,000\nBản dịch\n"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.srt"
            path.write_text(valid, encoding="utf-8-sig")
            self.assertEqual(content_check.check_srt(path), [])
            path.write_text(valid.replace("00:00:02,000 -->", "00:00:01,500 -->"), encoding="utf-8")
            self.assertIn("overlaps", content_check.check_srt(path)[0])
            self.assertEqual(content_check.check_srt(path, allow_overlap=True), [])

    def test_japanese_title_length_and_hashtag(self):
        self.assertEqual(content_check.check_title("静かな朝 #物語", hashtag_count=1), [])
        self.assertFalse(content_check.check_title("日" * 100))
        self.assertTrue(content_check.check_title("日" * 101))
        self.assertTrue(content_check.check_title("静かな #物語 #家族", hashtag_count=1))
        self.assertTrue(content_check.check_title("#物語 静かな朝", hashtag_count=1))

    def test_verbatim_tsv_round_trip_with_embedded_newline(self):
        expected = [["中文", "日本語"], ["原文\r\n行\t2", '訳文\n「行」"2"']]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "output.tsv"
            with path.open("w", encoding="utf-8-sig", newline="") as file:
                csv.writer(file, delimiter="\t").writerows(expected)
            self.assertEqual(content_check.check_tsv(path, 2, expected), [])
            self.assertTrue(content_check.check_tsv(path, 3))
            self.assertTrue(content_check.check_tsv(path, 2, [["different"]]))


if __name__ == "__main__":
    unittest.main()
