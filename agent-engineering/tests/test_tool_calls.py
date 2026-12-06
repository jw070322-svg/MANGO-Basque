"""Tool registration and invocation records. Python stdlib + Git."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "skills/agent-engineering/scripts/run.py"

SEARCH_PROGRAM = """\
import sys
from pathlib import Path
query = sys.argv[1]
root = Path('.')
matches = []
for path in sorted(root.rglob('*.txt')):
    try:
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if query in line:
                matches.append(path.as_posix() + ':' + str(number) + ':' + line)
    except UnicodeDecodeError:
        pass
if matches:
    print(chr(10).join(matches))
    raise SystemExit(0)
raise SystemExit(1)
"""

TOOL_DECLARATION = {
    "id": "context.search",
    "stage": "implement",
    "purpose_hint": "Locate text patterns inside the worktree",
    "kind": "observational",
    "argv": ["{python}", "-I", "-c", SEARCH_PROGRAM, "{query}"],
    "inputs": {"query": "string"},
    "timeout_seconds": 15,
    "criterion": "Exit 0 prints path:line:text matches; exit 1 with no matches is a valid observation",
}


class ToolCallTest(unittest.TestCase):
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
        self.git("config", "user.name", "Tool Fixture", cwd=self.primary)
        self.git("config", "user.email", "fixture@example.invalid", cwd=self.primary)
        (self.primary / "notes.txt").write_text("alpha marker here\n", encoding="utf-8")
        (self.primary / "feature.txt").write_text("pending\n", encoding="utf-8")
        self.git("add", "--", "notes.txt", "feature.txt", cwd=self.primary)
        self.git("commit", "-m", "seed fixture", cwd=self.primary)
        self.git("worktree", "add", "-b", "fixture", str(self.tree), cwd=self.primary)
        self.feature = self.tree / "feature.txt"
        self.task_path = self.root / "task.json"
        self.run_dir = self.root / "run evidence"
        self.task = {
            "task_id": "tool-fixture",
            "goal": "Observe the worktree with registered tools",
            "worktree": str(self.tree),
            "git_common_dir": self.git("rev-parse", "--path-format=absolute", "--git-common-dir"),
            "branch": "fixture",
            "start_sha": self.git("rev-parse", "HEAD"),
            "allowed_paths": ["feature.txt"],
            "checks": [{
                "id": "behaviour",
                "criterion": "feature.txt contains ready",
                "argv": ["{python}", "-c",
                         "from pathlib import Path; import sys; "
                         "value = Path('feature.txt').read_text(encoding='utf-8').strip(); "
                         "print(value); sys.exit(0 if value == 'ready' else 1)"],
            }],
            "tools": [dict(TOOL_DECLARATION)],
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

    def cli(self, action, *, ok=True, extra=()):
        command = [sys.executable, str(RUNNER), action, "--task", str(self.task_path),
                   "--run-dir", str(self.run_dir), *extra]
        result = subprocess.run(command, cwd=self.root, env=self.env,
                                capture_output=True, timeout=30)
        diagnostic = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        self.assertEqual(result.returncode == 0, ok, f"{action}: {diagnostic}")
        return diagnostic

    def tool(self, *, purpose="Locate the marker", ok=True, extra=()):
        return self.cli("tool", ok=ok, extra=("--tool", "context.search",
                                              "--purpose", purpose, *extra))

    def read_state(self):
        return json.loads((self.run_dir / "state.json").read_text(encoding="utf-8"))

    def events(self):
        lines = (self.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line]

    def ready(self):
        self.feature.write_text("ready\n", encoding="utf-8")

    def test_decision_links_failed_check_across_retry(self):
        self.cli("start")
        self.cli("verify", ok=False)
        decision = ("--decision", "Fix the fixture", "--reason", "Value is pending",
                    "--result", "Rerun the original check", "--evidence")
        self.cli("decision", ok=False, extra=(*decision, "baseline.json"))
        first_log = "attempt-001-check-001.log"
        self.cli("decision", extra=(*decision, first_log))
        self.ready()
        self.cli("verify")
        self.cli("finish")
        recorded = next(event for event in self.events() if event["event"] == "decision")
        self.assertEqual(recorded["evidence"]["path"], first_log)
        self.assertEqual(recorded["attempt"], 1)
        handoff = (self.run_dir / "HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn(f"[{first_log}]({first_log})", handoff)
        (self.run_dir / first_log).write_text("altered", encoding="utf-8")
        self.cli("finish", ok=False)

    def test_manifest_without_tools_rejects_tool_action(self):
        del self.task["tools"]
        self.save_task()
        self.cli("start")
        self.tool(ok=False)

    def test_declaration_validation_blocks_start(self):
        self.task["tools"].append(dict(TOOL_DECLARATION))
        self.save_task()
        self.cli("start", ok=False)
        self.task["tools"] = [dict(TOOL_DECLARATION, stage="verify")]
        self.save_task()
        self.cli("start", ok=False)
        self.task["tools"] = [dict(TOOL_DECLARATION, inputs={})]
        self.save_task()
        self.cli("start", ok=False)
        self.assertFalse((self.run_dir / "state.json").exists())

    def test_invocation_records_evidence_state_and_events(self):
        self.cli("start")
        self.tool(extra=("--arg", "query=marker"))
        state = self.read_state()
        self.assertEqual(len(state["tools_used"]), 1)
        record = state["tools_used"][0]
        self.assertEqual(record["tool_id"], "context.search")
        self.assertEqual(record["purpose"], "Locate the marker")
        self.assertEqual(record["returncode"], 0)
        self.assertIn("context.search", record["output"]["path"])
        output = self.run_dir / record["output"]["path"]
        self.assertTrue(output.is_file())
        self.assertIn("alpha marker here", output.read_text(encoding="utf-8"))
        kinds = [event["event"] for event in self.events()]
        self.assertIn("tool_start", kinds)
        self.assertIn("tool_result", kinds)

    def test_no_match_is_a_valid_observation(self):
        self.cli("start")
        diagnostic = self.tool(extra=("--arg", "query=absent-token"), ok=True)
        state = self.read_state()
        self.assertEqual(state["tools_used"][0]["returncode"], 1)
        self.assertIn("tool-fixture", diagnostic)

    def test_stage_gating_allows_blocked_recovery(self):
        self.tool(ok=False)
        self.assertFalse((self.run_dir / "state.json").exists())
        self.cli("start")
        self.tool(extra=("--arg", "query=marker"))
        self.cli("verify", ok=False)
        state = self.read_state()
        self.assertEqual(state["state"], "blocked")
        self.tool(extra=("--arg", "query=marker"))
        self.ready()
        self.cli("verify")
        self.cli("finish")
        self.tool(ok=False)
        self.assertEqual(len(self.read_state()["tools_used"]), 2)

    def test_argument_validation(self):
        self.cli("start")
        self.tool(extra=(), ok=False)
        self.tool(extra=("--arg", "query=marker", "--arg", "extra=1"), ok=False)

    def test_zero_input_tool(self):
        self.task["tools"].append({
            "id": "context.inventory",
            "stage": "implement",
            "purpose_hint": "List worktree text files in one call",
            "kind": "observational",
            "argv": ["{python}", "-I", "-c",
                     "import sys\nfrom pathlib import Path\n"
                     "for path in sorted(Path('.').rglob('*.txt')):\n"
                     "    print(path.as_posix(), path.stat().st_size)\n"],
            "inputs": {},
            "timeout_seconds": 15,
            "criterion": "Exit 0 prints one path and byte size per line",
        })
        self.save_task()
        self.cli("start")
        self.cli("tool", extra=("--tool", "context.inventory",
                                "--purpose", "List inputs"))
        state = self.read_state()
        log = self.run_dir / state["tools_used"][0]["output"]["path"]
        self.assertIn("notes.txt", log.read_text(encoding="utf-8"))

    def test_tool_evidence_tamper_blocks_finish(self):
        self.cli("start")
        self.tool(extra=("--arg", "query=marker"))
        self.ready()
        self.cli("verify")
        state = self.read_state()
        tampered = self.run_dir / state["tools_used"][0]["output"]["path"]
        tampered.write_text("edited evidence", encoding="utf-8")
        self.cli("finish", ok=False)
        self.assertFalse(any(event["event"] == "finish" for event in self.events()))


if __name__ == "__main__":
    unittest.main()
