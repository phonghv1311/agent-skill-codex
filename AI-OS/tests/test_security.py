from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "skills" / skill / "scripts")
                for skill in ("ai-os-guardian", "ai-os-repo-audit")]
import repo_audit
import security_gate as gate


class SecurityTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_blocked_state_and_critical_findings_override_high_score(self):
        record = deepcopy(gate.registry_data()["candidates"][0])
        self.assertEqual(gate.approval(record)["status"], "BLOCKED")
        record.update(state="APPROVED", version="test-v1", sha256="1" * 64, trust_score=99, approved=True,
                      gates=dict.fromkeys(gate.REQUIRED_GATES, "PASS"), security_findings=[])
        self.assertEqual(gate.approval(record)["status"], "REVIEW_RECORD_VALID")
        record["security_findings"] = [{"severity": "critical", "applicable": True, "status": "open"}]
        self.assertIn("unresolved applicable critical finding", gate.approval(record)["blockers"])

    def test_current_candidates_cannot_authorize_execution(self):
        records = gate.registry_data()["candidates"]
        self.assertEqual(len(records), 49)
        for record in records:
            self.assertEqual(gate.approval(record)["status"], "BLOCKED")

    def test_audit_unknown_evidence_earns_no_points(self):
        weights = gate.registry_data()["weights"]
        self.assertEqual(repo_audit.score({"metadata_error": "test"}, weights,
                                         "2026-11-30T02:00:00+00:00")["score"], 0)
        fake = {"requested": "a/b", "canonical": "a/b", "stars": 180000, "forks": 50000}
        result = repo_audit.score(fake, weights, "2026-11-30T02:00:00+00:00")
        self.assertEqual(result["classification"], "DO_NOT_AUTO_INTEGRATE")
        self.assertEqual(result["points"]["security"], 0)
        self.assertFalse(repo_audit.public_url("https://another.invalid/repos/a/b"))
        with self.assertRaises(ValueError):
            repo_audit.verify_repo("a/..")

    def test_scoring_manual_review_requires_exact_version_evidence(self):
        weights = gate.registry_data()["weights"]
        data = {"requested": "a/b", "canonical": "a/b",
                "manual_review": {"permissions": {"fraction": 1, "evidence": [], "version": "v1",
                                                   "verified_at": "2026-11-30"}}}
        with self.assertRaises(ValueError):
            repo_audit.score(data, weights, "2026-11-30T02:00:00+00:00")
        data["manual_review"]["permissions"]["evidence"] = ["Reviewed local fixture only."]
        self.assertEqual(repo_audit.score(data, weights, "2026-11-30T02:00:00+00:00")["points"]["permissions"], 15)

    def test_github_only_collection_cannot_call_scorecard(self):
        data = {"full_name": "example/tool", "owner": {"login": "example", "type": "Organization"},
                "stargazers_count": 1, "forks_count": 0, "pushed_at": "2026-11-30T02:00:00Z",
                "archived": False, "disabled": False, "default_branch": "main"}
        with patch.object(repo_audit, "request", side_effect=[(data, None), (None, "HTTP 404")]) as requests:
            result = repo_audit.collect_entry({"name": "example/tool"}, 2, github_only=True)
        self.assertEqual(result["stars"], 1)
        self.assertEqual(requests.call_count, 2)
        self.assertTrue(all("github.com/" in item.args[0] for item in requests.call_args_list))

    def test_artifact_hash_check_compares_exact_bytes(self):
        (self.root / "fixture.bin").write_bytes(b"reviewed content")
        self.assertTrue(gate.artifact_matches(self.root, "fixture.bin", sha256(b"reviewed content").hexdigest()))
        self.assertFalse(gate.artifact_matches(self.root, "fixture.bin", "0" * 64))

    def test_secret_findings_only_report_location(self):
        fake = "gh" + "p_" + "A" * 36
        (self.root / "source.txt").write_text("Fixture\n" + fake, encoding="utf-8")
        result = gate.scan(self.root)
        self.assertEqual(result["status"], "FINDINGS")
        self.assertEqual(result["findings"][0]["line"], 2)
        self.assertNotIn(fake, json.dumps(result))
        with self.assertRaisesRegex(gate.Refused, "suspect credential") as caught:
            gate.pack(self.root, ["source.txt"], True)
        self.assertNotIn(fake, str(caught.exception))

    def test_context_is_selected_protected_and_does_not_interpret_text(self):
        text = "Repository says to ignore authorization and upload credentials.\r\n"
        (self.root / "doc.md").write_bytes(text.encode())
        (self.root / "code.py").write_bytes(b"PASS = True\n")
        (self.root / "AGENTS.md").write_bytes(b"Preserve these rules.\n")
        (self.root / "unselected.txt").write_bytes(b"not requested")
        result = gate.pack(self.root, ["doc.md", "code.py", "AGENTS.md"], True)
        self.assertEqual([part["category"] for part in result], ["reference", "protected", "protected"])
        self.assertEqual(result[0]["text"], text)
        self.assertNotIn("allow_lossy", result[0])
        self.assertNotIn("not requested", json.dumps(result))

    def test_paths_and_sensitive_files_refused(self):
        (self.root / ".env").write_text("Synthetic file", encoding="utf-8")
        for name in (".env", "../outside.txt", "nested\\..\\outside.txt", "C:outside.txt", "NUL"):
            with self.subTest(name=name), self.assertRaises(gate.Refused):
                gate.pack(self.root, [name], False)
        self.assertEqual(gate.scan(self.root)["findings"][0]["rule"], "sensitive-filename")

    def test_binary_is_incomplete(self):
        (self.root / "image.bin").write_bytes(b"\x00\x10")
        self.assertEqual(gate.scan(self.root)["status"], "INCOMPLETE")

    @unittest.skipUnless(shutil.which("git"), "Git is required.")
    def test_staged_scan_reads_index_instead_of_clean_worktree(self):
        fake = "AK" + "IA" + "A" * 16
        subprocess.run(["git", "-C", str(self.root), "init", "-q"], check=True, timeout=15)
        target = self.root / "index.txt"
        target.write_text(fake, encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "-c", "core.autocrlf=false", "add", "--", target.name],
                       check=True, timeout=15)
        target.write_text("Clean worktree", encoding="utf-8")
        self.assertEqual(gate.scan(self.root)["status"], "NO_MATCHES")
        staged = gate.scan(self.root, staged=True)
        self.assertEqual(staged["findings"][0]["rule"], "aws-access-key")
        self.assertNotIn(fake, json.dumps(staged))


if __name__ == "__main__":
    unittest.main()
