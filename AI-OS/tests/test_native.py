"""Opt-in integration tests against the locally installed Codex CLI."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENABLED = os.getenv("AI_OS_NATIVE") == "1"
CORE = ("ai-os-vibe", "ai-os-dev", "ai-os-work", "ai-os-content", "ai-os-context",
        "ai-os-learn", "ai-os-guardian", "auto-ui-ux-designer")


class ResponseFixture(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        self.server.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        item = {
            "id": "msg_ai_os", "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": "fixture response", "annotations": []}],
        }
        response = {
            "id": "resp_ai_os", "object": "response", "created_at": 0, "status": "completed",
            "model": "gpt-6.2-sol", "output": [item],
            "usage": {
                "input_tokens": 0, "input_tokens_details": {"cached_tokens": 0},
                "output_tokens": 0, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 0,
            },
        }
        events = [
            {"type": "response.created", "response": {**response, "status": "in_progress", "output": []}},
            {"type": "response.output_item.done", "output_index": 0, "item": item},
            {"type": "response.completed", "response": response},
        ]
        body = "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@unittest.skipUnless(ENABLED, "Enable Codex integration with AI_OS_NATIVE=1.")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codex = shutil.which("codex")
        cls.git = shutil.which("git")
        if not cls.codex or not cls.git:
            raise unittest.SkipTest("Codex CLI and Git are required.")
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.tmp = Path(temp.name)
        cls.home = cls.tmp / "codex-profile"
        cls.env = {
            name: value for name, value in os.environ.items()
            if name.upper() not in {
                "OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_API_KEY", "CODEX_THREAD_ID",
                "CODEX_HOME", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
            }
        }
        cls.env.update(CODEX_HOME=str(cls.home), NO_PROXY="localhost,127.0.0.1", GIT_CONFIG_NOSYSTEM="1")
        source = cls.tmp / "package"
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(
            [sys.executable, "-B", str(source / "ai_os.py"), "install", "--apply",
             "--skills-root", str(cls.home / "skills")],
            env=cls.env, check=True, capture_output=True, timeout=20,
        )
        source.rename(cls.tmp / "detached-package")
        subprocess.run(
            [sys.executable, "-B", str(cls.home / "ai-os" / "ai_os.py"), "doctor",
             "--skills-root", str(cls.home / "skills")],
            env=cls.env, check=True, capture_output=True, timeout=20,
        )
        cls.repo_a, cls.repo_b, cls.plain = (cls.tmp / name for name in ("repo-a", "repo-b", "plain"))
        for root in (cls.repo_a, cls.repo_b, cls.plain):
            root.mkdir()
        for root in (cls.repo_a, cls.repo_b):
            subprocess.run([cls.git, "init", "-q"], env=cls.env, cwd=root, check=True, timeout=20)
        (cls.repo_a / "AGENTS.md").write_text("Precedence check value is ROOT-A.", encoding="utf-8")
        cls.nested = cls.repo_a / "nested"
        cls.nested.mkdir()
        (cls.nested / "AGENTS.md").write_text("Precedence check value is HIDDEN.", encoding="utf-8")
        (cls.nested / "AGENTS.override.md").write_text("Precedence check value is NESTED-A.", encoding="utf-8")
        (cls.repo_b / "PROJECT-GUIDE.md").write_text("Precedence check value is FALLBACK-B.", encoding="utf-8")
        note = cls.repo_a / ".ai-os" / "project-context.md"
        note.parent.mkdir()
        note.write_text("UNRELATED-PROJECT-KNOWLEDGE.", encoding="utf-8")

    def run_codex(self, args, cwd):
        return subprocess.run(
            [self.codex, *args], cwd=cwd, env=self.env, capture_output=True, stdin=subprocess.DEVNULL,
            encoding="utf-8", errors="replace", timeout=35,
        )

    def prompt(self, cwd, *overrides):
        result = self.run_codex(["debug", "prompt-input", *overrides, "Summarize the current instructions."], cwd)
        self.assertEqual(result.returncode, 0, result.stderr)
        return "\n".join(
            part["text"] for item in json.loads(result.stdout)
            for part in item.get("content", []) if "text" in part
        )

    def test_native_guidance_and_skills_across_independent_roots(self):
        for cwd in (self.repo_a, self.repo_b, self.plain):
            with self.subTest(directory=cwd.name):
                before = set(cwd.iterdir())
                prompt = self.prompt(cwd)
                self.assertIn("## AI-OS workflow defaults", prompt)
                for name in CORE:
                    self.assertIn(f"- {name}:", prompt)
                self.assertNotIn("- ai-os-repo-audit:", prompt)
                self.assertNotIn("Identify the intended user, the one workflow", prompt)
                self.assertNotIn("UNRELATED-PROJECT-KNOWLEDGE", prompt)
                self.assertEqual(before, set(cwd.iterdir()))

    def test_nested_override_and_configured_fallback(self):
        prompt = self.prompt(self.nested)
        self.assertLess(prompt.index("## AI-OS workflow defaults"), prompt.index("ROOT-A"))
        self.assertLess(prompt.index("ROOT-A"), prompt.index("NESTED-A"))
        self.assertNotIn("HIDDEN", prompt)
        self.assertNotIn("FALLBACK-B", self.prompt(self.repo_b))
        self.assertIn("FALLBACK-B", self.prompt(
            self.repo_b, "-c", 'project_doc_fallback_filenames=["PROJECT-GUIDE.md"]',
        ))

    def test_explicit_skill_is_injected_into_real_codex_request(self):
        with HTTPServer(("127.0.0.1", 0), ResponseFixture) as server:
            server.requests = []
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                result = self.run_codex([
                    "--no-daemon", "--disable", "plugins", "--disable", "remote_plugin",
                    "-s", "read-only", "-a", "never",
                    "-m", "gpt-6.2-sol", "-c", 'model_provider="ai_os_fixture"',
                    "-c", 'model_providers.ai_os_fixture.name="AI-OS test fixture"',
                    "-c", f'model_providers.ai_os_fixture.base_url="http://127.0.0.1:{server.server_port}/v1"',
                    "-c", 'model_providers.ai_os_fixture.wire_api="responses"',
                    "-c", "model_providers.ai_os_fixture.request_max_retries=0",
                    "-c", "model_providers.ai_os_fixture.stream_max_retries=0",
                    "-c", 'web_search="disabled"',
                    "exec", "--json", "--ephemeral", "--skip-git-repo-check",
                    "Use $ai-os-dev and $auto-ui-ux-designer to review a read-only frontend fixture.",
                ], self.plain)
            except subprocess.TimeoutExpired as error:
                self.fail(f"Codex turn timed out, with {len(server.requests)} loopback requests. "
                          f"stdout={error.stdout!r}\nstderr={error.stderr!r}")
            finally:
                server.shutdown()
                worker.join()
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue(server.requests, "Codex did not send a request to the local fixture.")
            payload = json.dumps(server.requests[0], ensure_ascii=False)
            self.assertIn("Trace the user-visible entry point and its callers", payload)
            self.assertIn("For a new UI, choose a visual direction suited to the product", payload)
            self.assertNotIn("Identify the intended user, the one workflow", payload)


if __name__ == "__main__":
    unittest.main()
