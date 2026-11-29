"""Create a fresh sample repository and task manifest for the work loop.

Task: generate inventory.json — paths sorted by name, each entry with the
relative path and the byte count. notes.txt contains Chinese characters so the
character-count/byte-count difference is observable. Acceptance is the
independent validate_inventory.py program. Only local files, Git and Python.

Usage: python -B replay_sample.py NEW_DIRECTORY [--toolset baseline|candidate] [--heldout]
"""

import argparse
import json
from pathlib import Path
import subprocess

RUNNER = Path(__file__).resolve().parents[2] / "skills/agent-engineering/scripts/run.py"
VALIDATOR = Path(__file__).resolve().parent / "validate_inventory.py"

ALPHA_TEXT = "alpha sample line\nanother line\n"
NOTES_TEXT = "中文笔记:字符数与字节数不同,这个占位文件让差异可以被观察。\n"
HELDOUT_TEXT = "held out beta sample\nwith more lines to shift the byte layout\n"

SEARCH_PROGRAM = """\
import sys
from pathlib import Path
query = sys.argv[1]
matches = []
for path in sorted(Path('.').rglob('*.txt')):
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

READ_FILE_PROGRAM = """\
import sys
from pathlib import Path
target = Path(sys.argv[1]).resolve()
root = Path('.').resolve()
if target.is_file() and target.is_relative_to(root):
    sys.stdout.write(target.read_text(encoding='utf-8'))
    raise SystemExit(0)
raise SystemExit(1)
"""

READ_INPUTS_PROGRAM = """\
import sys
from pathlib import Path
for path in sorted(Path('.').rglob('*.txt')):
    print(path.as_posix() + chr(9) + str(path.stat().st_size))
"""


def build_tools(name: str) -> list[dict]:
    search = {
        "id": "context.search",
        "stage": "implement",
        "purpose_hint": "按文本模式定位工作树内的文件与行",
        "kind": "observational",
        "argv": ["{python}", "-I", "-c", SEARCH_PROGRAM, "{query}"],
        "inputs": {"query": "string"},
        "timeout_seconds": 15,
        "criterion": "退出码 0 打印 path:line:text 命中行;退出码 1 表示无命中,是有效观察",
    }
    read_file = {
        "id": "context.read_file",
        "stage": "implement",
        "purpose_hint": "读取工作树内单个文本文件",
        "kind": "observational",
        "argv": ["{python}", "-I", "-c", READ_FILE_PROGRAM, "{path}"],
        "inputs": {"path": "string"},
        "timeout_seconds": 15,
        "criterion": "退出码 0 打印文件全文;退出码 1 表示路径不存在、越界或不是常规文件",
    }
    read_inputs = {
        "id": "context.read_inputs",
        "stage": "implement",
        "purpose_hint": "一次调用列出全部输入文本文件及其字节大小",
        "kind": "observational",
        "argv": ["{python}", "-I", "-c", READ_INPUTS_PROGRAM],
        "inputs": {},
        "timeout_seconds": 15,
        "criterion": "退出码 0 时每行输出 path<TAB>bytes",
    }
    if name == "baseline":
        return [search, read_file]
    if name == "candidate":
        return [search, read_inputs]
    raise ValueError(name)


def replay(folder: Path, toolset: str, heldout: bool) -> None:
    folder.mkdir(parents=True, exist_ok=False)
    tree = folder / "checkout"
    tree.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(tree), *args], text=True).strip()

    git("init", "-q", "-b", "workloop")
    (tree / "alpha.txt").write_text(ALPHA_TEXT, encoding="utf-8")
    (tree / "notes.txt").write_text(NOTES_TEXT, encoding="utf-8")
    inputs = ["alpha.txt", "notes.txt"]
    if heldout:
        (tree / "beta.txt").write_text(HELDOUT_TEXT, encoding="utf-8")
        inputs.append("beta.txt")
    git("add", "alpha.txt", "notes.txt", *(["beta.txt"] if heldout else []))
    git("-c", "user.name=Workloop fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgSign=false", "commit", "-qm", "Seed sample inputs")

    task = {
        "task_id": "workloop-inventory",
        "goal": "生成 inventory.json:路径按名称排序,每项包含相对路径和字节数",
        "worktree": str(tree),
        "git_common_dir": git("rev-parse", "--path-format=absolute", "--git-common-dir"),
        "branch": "workloop",
        "start_sha": git("rev-parse", "HEAD"),
        "allowed_paths": ["inventory.json"],
        "checks": [{
            "id": "inventory-bytes",
            "criterion": "inventory.json 与独立读取程序算出的字节清单一致,路径按名称排序",
            "argv": ["{python}", "-I", str(VALIDATOR), str(tree)],
        }],
        "tools": build_tools(toolset),
        "max_attempts": 3,
        "timeout_seconds": 20,
    }
    manifest = folder / "task.json"
    manifest.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="new fixture directory")
    parser.add_argument("--toolset", choices=("baseline", "candidate"), default="baseline")
    parser.add_argument("--heldout", action="store_true",
                        help="also commit beta.txt as the held-out sample")
    args = parser.parse_args()
    replay(args.folder.resolve(), args.toolset, args.heldout)


if __name__ == "__main__":
    main()
