"""Offline budget precheck and a worked formula example for agent-engineering."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys


PROFILE = Path(__file__).resolve().parents[1] / "references" / "capabilities.v1.json"


def bounded_int(value, maximum, name):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be a positive integer no greater than {maximum}")
    return value


def precheck(task, profile):
    """Check planned budgets; this invokes no task commands."""
    if not isinstance(task, dict):
        raise ValueError("task must be a JSON object")
    limits = profile["verification"]
    attempts = bounded_int(task.get("max_attempts"), limits["max_attempts"], "max_attempts")
    timeout = bounded_int(task.get("timeout_seconds"), limits["max_timeout_seconds"],
                          "timeout_seconds")
    checks = task.get("checks")
    if not isinstance(checks, list):
        raise ValueError("checks must be a JSON array")
    count = bounded_int(len(checks), limits["max_checks"], "number of checks")
    tools = task.get("tools", [])
    if not isinstance(tools, list):
        raise ValueError("tools must be a JSON array")
    for i, tool in enumerate(tools):
        if not isinstance(tool, dict):
            raise ValueError(f"tools[{i}] must be an object")
        bounded_int(tool.get("timeout_seconds"), limits["max_timeout_seconds"],
                    f"tools[{i}].timeout_seconds")
    return {"status": "budget_fits", "attempts": attempts, "checks": count,
            "timeout_seconds": timeout, "runtime_checks_run": False}


def distance_km(speed, speed_unit, duration, duration_unit):
    """An exact, deliberately narrow example; does not parse arbitrary formulas."""
    if speed_unit != "km/h" or duration_unit != "s":
        raise ValueError("convert to km/h and seconds before applying this formula")
    if (type(speed) is not int or type(duration) is not int or
            speed < 0 or duration < 0):
        raise ValueError("example inputs must be nonnegative whole numbers")
    return Fraction(speed * duration, 3600)


def example():
    # Frozen hand-worked reference: 20 m/s × 1500 s = 30000 m = 30 km.
    known = [(72, 1500, Fraction(30)), (72, 0, Fraction(0))]
    for speed, duration, expected in known:
        if distance_km(speed, "km/h", duration, "s") != expected:
            raise ValueError("formula result disagrees with the hand-worked reference")
    negative = [(72, "mph", 1500, "s"), (72, "km/h", -1, "s"),
                (None, "km/h", 1500, "s")]
    for case in negative:
        try:
            distance_km(*case)
        except ValueError:
            continue
        raise ValueError("formula accepted an invalid input")
    return {"status": "synthetic_example_passed", "distance_km": 30,
            "valid_cases": len(known), "rejected_cases": len(negative)}


def unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    budget = sub.add_parser("budget", help="precheck a local trusted task manifest")
    budget.add_argument("task", type=Path)
    sub.add_parser("example", help="verify the bundled synthetic formula")
    args = parser.parse_args()
    try:
        result = (precheck(read_json(args.task), read_json(PROFILE))
                  if args.mode == "budget" else example())
    except (ValueError, OSError) as exc:
        print(f"incomplete: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
