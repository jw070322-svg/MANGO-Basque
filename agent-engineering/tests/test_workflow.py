"""Exercise the public CLI in a disposable linked worktree. Python stdlib + Git."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "skills/agent-engineering/scripts/run.py"
OUTPUT_MARKER = b"behaviour: fixture accepted"
CHECK_PROGRAM = """\
from pathlib import Path
import sys
counter = Path(sys.argv[1])
with counter.open("a", encoding="utf-8") as stream:
    stream.write("ran\\n")
if Path("feature.txt").read_text(encoding="utf-8").strip() != "ready":
    raise SystemExit(17)
print(": ".join(["behaviour", "fixture accepted"]))
"""


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.primary = self.root / "main repository"
        self.primary.mkdir()
        self.tree = self.root / "agent worktree"
        self.env = {
            k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")
        }
        self.env.update({
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
        })
        self.git("init", "-b", "main", cwd=self.primary)
        self.git("config", "user.name", "Workflow Fixture", cwd=self.primary)
        self.git("config", "user.email", "fixture@example.invalid", cwd=self.primary)
        (self.primary / "feature.txt").write_text("pending\n", encoding="utf-8")
        (self.primary / "unrelated.txt").write_text("original\n", encoding="utf-8")
        self.git("add", "--", "feature.txt", "unrelated.txt", cwd=self.primary)
        self.git("commit", "-m", "seed fixture", cwd=self.primary)
        self.git("worktree", "add", "-b", "fixture", str(self.tree), cwd=self.primary)
        self.feature = self.tree / "feature.txt"
        self.counter = self.root / "check calls.txt"
        self.task_path = self.root / "task.json"
        self.run_dir = self.root / "run evidence"
        self.task = {
            "task_id": "fixture",
            "goal": "Accept the ready state",
            "worktree": str(self.tree),
            "git_common_dir": self.git("rev-parse", "--path-format=absolute", "--git-common-dir"),
            "branch": "fixture",
            "start_sha": self.git("rev-parse", "HEAD"),
            "allowed_paths": ["feature.txt"],
            "checks": [{
                "id": "behaviour",
                "criterion": "feature.txt contains ready",
                "argv": ["{python}", "-c", CHECK_PROGRAM, str(self.counter)],
            }],
            "max_attempts": 2,
            "timeout_seconds": 10,
        }
        self.save_task()

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.tree, env=self.env, capture_output=True,
            text=True, encoding="utf-8", check=True, timeout=20,
        ).stdout.strip()

    def save_task(self):
        self.task_path.write_text(json.dumps(self.task), encoding="utf-8")

    def cli(self, stage, *, ok=True):
        result = subprocess.run(
            [sys.executable, str(RUNNER), stage, "--task", str(self.task_path),
             "--run-dir", str(self.run_dir)],
            cwd=self.root, env=self.env, capture_output=True, timeout=30,
        )
        diagnostic = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        self.assertEqual(result.returncode == 0, ok, f"{stage}: {diagnostic}")
        return diagnostic

    def ready(self):
        self.feature.write_text("ready\n", encoding="utf-8")

    def calls(self):
        if not self.counter.exists():
            return 0
        return len(self.counter.read_text(encoding="utf-8").splitlines())

    def output_file(self):
        matches = [p for p in self.run_dir.rglob("*")
                   if p.is_file() and OUTPUT_MARKER in p.read_bytes()]
        self.assertTrue(matches, "missing inspectable check output")
        return next((p for p in matches if p.read_bytes().strip() == OUTPUT_MARKER), matches[0])

    def test_handoff_in_linked_worktree_with_existing_unrelated_changes(self):
        unrelated = self.tree / "unrelated.txt"
        unrelated.write_text("another task staged this", encoding="utf-8")
        self.git("add", "--", "unrelated.txt")
        unrelated.write_text("another task also changed the worktree", encoding="utf-8")
        (self.tree / "third party.txt").write_text("preserve me", encoding="utf-8")
        before = self.git("status", "--porcelain", "--untracked-files=all")
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.cli("finish")
        self.cli("status")
        self.assertEqual(self.calls(), 1)
        self.assertIn("preserve me", (self.tree / "third party.txt").read_text(encoding="utf-8"))
        self.assertEqual(self.git("show", ":unrelated.txt"), "another task staged this")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.task["start_sha"])
        after = self.git("status", "--porcelain", "--untracked-files=all")
        for line in before.splitlines():
            self.assertIn(line, after)
        handoff = (self.run_dir / "HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn("Set-Location -LiteralPath", handoff)
        self.assertIn(self.task["start_sha"], handoff)
        self.assertIn("feature.txt", handoff)
        self.output_file()

    def test_duplicate_requests_and_process_restart_do_not_repeat_check(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.cli("start")
        self.cli("verify")
        self.cli("finish")
        self.cli("finish")
        self.assertEqual(self.calls(), 1)

    def test_stale_evidence_for_same_git_status_requires_new_verify(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.feature.write_text("ready  \n", encoding="utf-8")
        self.cli("finish", ok=False)
        self.assertFalse((self.run_dir / "HANDOFF.md").exists())
        self.cli("verify")
        self.cli("finish")
        self.assertEqual(self.calls(), 2)

    def test_rejects_skipped_verification(self):
        self.cli("start")
        self.cli("finish", ok=False)
        self.assertEqual(self.calls(), 0)
        self.assertFalse((self.run_dir / "HANDOFF.md").exists())

    def test_no_checks(self):
        self.task["checks"] = []
        self.save_task()
        self.cli("start", ok=False)

    def test_changed_check_manifest_cannot_reuse_success(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.task["checks"][0]["criterion"] = "Different task"
        self.save_task()
        self.cli("finish", ok=False)
        self.assertFalse((self.run_dir / "HANDOFF.md").exists())

    def test_failed_check_can_be_fixed_within_budget(self):
        self.cli("start")
        self.cli("verify", ok=False)
        self.cli("finish", ok=False)
        self.ready()
        self.cli("verify")
        self.cli("finish")
        self.assertEqual(self.calls(), 2)

    def test_attempt_limit_survives_new_process(self):
        self.task["max_attempts"] = 1
        self.save_task()
        self.cli("start")
        self.cli("verify", ok=False)
        self.ready()
        self.cli("verify", ok=False)
        self.assertEqual(self.calls(), 1)
        self.cli("finish", ok=False)

    def test_wrong_branch(self):
        self.task["branch"] = "main"
        self.save_task()
        self.cli("start", ok=False)

    def test_head_changes_after_verification(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.git("commit", "--allow-empty", "-m", "new revision")
        self.cli("finish", ok=False)
        self.assertFalse((self.run_dir / "HANDOFF.md").exists())

    def test_all_criteria_must_pass(self):
        self.task["checks"].append({
            "id": "additional",
            "criterion": "Independently check an unmet criterion",
            "argv": ["{python}", "-c", "raise SystemExit(5)"],
        })
        self.save_task()
        self.cli("start")
        self.ready()
        self.cli("verify", ok=False)
        self.assertEqual(self.calls(), 1)
        self.cli("finish", ok=False)

    def test_timeout_consumes_attempt_and_blocks_finish(self):
        self.task["max_attempts"] = 1
        self.task["timeout_seconds"] = 1
        self.task["checks"][0]["argv"] = ["{python}", "-c", "import time; time.sleep(6)"]
        self.save_task()
        self.cli("start")
        self.cli("verify", ok=False)
        self.cli("verify", ok=False)
        self.cli("finish", ok=False)

    def test_outside_path_in_allowlist(self):
        self.task["allowed_paths"] = ["../task.json"]
        self.save_task()
        self.cli("start", ok=False)

    def test_detects_change_to_existing_dirty_unrelated_file(self):
        unrelated = self.tree / "unrelated.txt"
        unrelated.write_text("prior unrelated work", encoding="utf-8")
        self.cli("start")
        self.ready()
        unrelated.write_text("modified unrelated work", encoding="utf-8")
        self.cli("verify", ok=False)
        self.assertEqual(self.calls(), 0)

    def test_undeclared_untracked_file(self):
        self.cli("start")
        self.ready()
        (self.tree / "unplanned.txt").write_text("outside scope", encoding="utf-8")
        self.cli("verify", ok=False)
        self.assertEqual(self.calls(), 0)

    def test_output_tamper(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.output_file().write_text("edited evidence", encoding="utf-8")
        self.cli("finish", ok=False)

    def test_output_missing(self):
        self.cli("start")
        self.ready()
        self.cli("verify")
        self.output_file().unlink()
        self.cli("finish", ok=False)


if __name__ == "__main__":
    unittest.main()
