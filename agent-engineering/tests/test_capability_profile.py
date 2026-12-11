"""Offline tests for the reusable personal-agent profile and budget command."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SKILL = Path(__file__).resolve().parents[1] / "skills/agent-engineering"
CHECK = SKILL / "scripts/profile_check.py"
SPEC = importlib.util.spec_from_file_location("profile_check", CHECK)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CapabilityTest(unittest.TestCase):
    def setUp(self):
        self.profile = MODULE.read_json(MODULE.PROFILE)
        # An invalid program is intentional: the budget precheck must not run it.
        self.task = {"max_attempts": 2, "timeout_seconds": 60,
                     "checks": [{"argv": ["must-not-run-this-command"]}]}

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(CHECK), *args],
                              capture_output=True, text=True, timeout=10)

    def test_public_defaults(self):
        self.assertEqual(self.profile["version"], 1)
        self.assertEqual(self.profile["allocation"], {
            "planning_architecture_and_review": {
                "model": "gpt-6.2-astra", "reasoning_effort": "ultra"},
            "implementation": {"model": "gpt-6.2-sol", "reasoning_effort": "max"},
        })
        self.assertEqual(self.profile["verification"]["network"], "offline")
        self.assertEqual(self.profile["verification"]["lint_scope"], "approved_changed_paths")
        self.assertEqual(self.profile["verification"]["on_unverified"], "incomplete")
        self.assertEqual(self.profile["publication"], {
            "mode": "draft_pr_only", "head": "owner_created", "merge": "owner_only",
        })

    def test_example_cli(self):
        result = self.cli("example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "status": "synthetic_example_passed", "distance_km": 30,
            "valid_cases": 2, "rejected_cases": 3,
        })

    def test_wrong_formula_is_rejected_against_fixed_reference(self):
        with patch.object(MODULE, "distance_km", return_value=0):
            with self.assertRaisesRegex(ValueError, "hand-worked"):
                MODULE.example()

    def test_independent_unit_conversion_confirms_ordinary_example(self):
        meters_per_second = 72000 // (60 * 60)
        self.assertEqual(MODULE.distance_km(72, "km/h", 1500, "s") * 1000,
                         meters_per_second * 1500)

    def test_budget_cli_never_invokes_task(self):
        with tempfile.TemporaryDirectory() as temp:
            task = Path(temp) / "task.json"
            task.write_text(json.dumps(self.task), encoding="utf-8")
            result = self.cli("budget", str(task))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {
                "status": "budget_fits", "attempts": 2, "checks": 1,
                "timeout_seconds": 60, "runtime_checks_run": False,
            })
            task.write_text(json.dumps({**self.task, "max_attempts": 3}), encoding="utf-8")
            rejected = self.cli("budget", str(task))
            self.assertEqual(rejected.returncode, 1)
            self.assertEqual(rejected.stdout, "")
            self.assertIn("incomplete: max_attempts", rejected.stderr)

    def test_budget_limits_fail_closed(self):
        invalid = (
            {"max_attempts": True}, {"timeout_seconds": 0},
            {"timeout_seconds": 61}, {"checks": []}, {"checks": [{}] * 9},
            {"tools": [{"timeout_seconds": 61}]}, {"tools": "run something"},
        )
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValueError):
                MODULE.precheck({**self.task, **change}, self.profile)

    def test_ambiguous_input_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            task = Path(temp) / "task.json"
            task.write_text('{"max_attempts":20,"max_attempts":1}', encoding="utf-8")
            result = self.cli("budget", str(task))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("duplicate JSON key", result.stderr)


if __name__ == "__main__":
    unittest.main()
