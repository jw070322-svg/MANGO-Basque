"""Independent acceptance program for the work loop sample.

Computes the byte-count inventory of a work tree by reading the filesystem
directly and compares it with the produced inventory.json. Fails with the
offending file, expected byte count and observed value.

Usage: python -I validate_inventory.py WORKTREE
"""

import json
import sys
from pathlib import Path


def expected_inventory(tree: Path) -> list[dict]:
    entries = []
    for path in sorted(tree.rglob("*")):
        if not path.is_file() or ".git" in path.parts or path.name == "inventory.json":
            continue
        entries.append({"path": path.relative_to(tree).as_posix(),
                        "bytes": path.stat().st_size})
    return entries


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_inventory.py WORKTREE")
        return 2
    tree = Path(argv[1]).resolve()
    inventory_path = tree / "inventory.json"
    if not inventory_path.is_file():
        print("missing inventory.json")
        return 1
    try:
        entries = json.loads(inventory_path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        print(f"inventory.json is not readable JSON: {exc}")
        return 1
    if not isinstance(entries, list):
        print("inventory.json must be a JSON array")
        return 1
    expected = expected_inventory(tree)
    ok = True
    seen = []
    for item in entries:
        if not isinstance(item, dict) or set(item) != {"path", "bytes"}:
            print(f"invalid inventory entry: {item!r}")
            ok = False
            continue
        seen.append(item["path"])
        match = next((e for e in expected if e["path"] == item["path"]), None)
        if match is None:
            print(f"unknown file in inventory: {item['path']}")
            ok = False
        elif item["bytes"] != match["bytes"]:
            print(f"{item['path']}: expected {match['bytes']} bytes (actual file size), "
                  f"got {item['bytes']}")
            ok = False
    missing = sorted(set(e["path"] for e in expected) - set(seen))
    if missing:
        print(f"missing files in inventory: {', '.join(missing)}")
        ok = False
    if seen != sorted(seen):
        print("inventory paths are not sorted by name")
        ok = False
    if ok:
        for entry in expected:
            print(f"{entry['path']}: {entry['bytes']} bytes")
        print("inventory matches actual byte counts")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
