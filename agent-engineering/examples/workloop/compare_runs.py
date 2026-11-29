"""Compare two runner run directories: attempts, invocations, durations, results.

Prints raw measured numbers only; conclusions belong to the report that cites
this output. Usage: python -B compare_runs.py RUN_A RUN_B
"""

import json
import sys
from pathlib import Path


def load(run_dir: str) -> dict:
    folder = Path(run_dir)
    state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    events = [json.loads(line) for line
              in (folder / "events.jsonl").read_text(encoding="utf-8").splitlines() if line]
    checks = [e for e in events if e["event"] == "check_result"]
    tools = [e for e in events if e["event"] == "tool_result"]
    return {
        "task_id": state.get("task_id"),
        "state": state.get("state"),
        "attempts": state.get("attempts"),
        "check_calls": len(checks),
        "check_ms": sum(e.get("duration_ms") or 0 for e in checks),
        "tool_calls": len(tools),
        "tool_ms": sum(e.get("duration_ms") or 0 for e in tools),
        "tools": ", ".join(sorted({e.get("tool_id") or "?" for e in tools})) or "-",
        "all_checks_passed": bool(checks) and all(e.get("returncode") == 0 for e in checks),
        "handoff": (folder / "HANDOFF.md").is_file(),
    }


def main(argv: list[str]) -> None:
    if len(argv) != 3:
        sys.exit("usage: compare_runs.py RUN_A RUN_B")
    left, right = load(argv[1]), load(argv[2])
    keys = ["task_id", "state", "attempts", "check_calls", "check_ms",
            "tool_calls", "tool_ms", "tools", "all_checks_passed", "handoff"]
    width = max(len(key) for key in keys) + 2
    print(f"{'metric':<{width}}{argv[1]}  |  {argv[2]}")
    for key in keys:
        print(f"{key:<{width}}{left[key]!s:<{len(argv[1])}}  |  {right[key]}")


if __name__ == "__main__":
    main(sys.argv)
