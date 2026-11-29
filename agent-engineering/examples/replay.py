"""Create a fresh local Git fixture and keep the failed and successful verification evidence."""
import json
from pathlib import Path
import subprocess
import sys

RUNNER = Path(__file__).resolve().parents[1] / "skills/agent-engineering/scripts/run.py"


def replay(folder):
    folder.mkdir(parents=True, exist_ok=False)
    tree = folder / "checkout"
    tree.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(tree), *args], text=True).strip()

    git("init", "-q", "-b", "demo")
    answer = tree / "answer.txt"
    answer.write_text("pending\n", encoding="utf-8")
    git("add", "answer.txt")
    git("-c", "user.name=Workflow fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgSign=false", "commit", "-qm", "Seed reproducible fixture")
    manifest = folder / "task.json"
    manifest.write_text(json.dumps({
        "task_id": "local-fixture", "goal": "Deliver the literal word ready",
        "worktree": str(tree), "git_common_dir": git("rev-parse", "--path-format=absolute", "--git-common-dir"),
        "branch": "demo", "start_sha": git("rev-parse", "HEAD"),
        "allowed_paths": ["answer.txt"],
        "checks": [{"id": "read-answer", "criterion": "Text stripped of surrounding whitespace equals ready",
                    "argv": ["{python}", "-I", "-c",
                             "from pathlib import Path; import sys; value=Path('answer.txt').read_text(encoding='utf-8').strip(); print(value); sys.exit(0 if value=='ready' else 1)"]}],
        "max_attempts": 2, "timeout_seconds": 15
    }, indent=2), encoding="utf-8")

    def action(name, success):
        result = subprocess.run([sys.executable, "-B", str(RUNNER), name, "--task", str(manifest),
                                 "--run-dir", str(folder / "evidence")], cwd=tree)
        if (result.returncode == 0) != success:
            raise RuntimeError(f"unexpected {name} result: {result.returncode}")

    action("start", True)
    action("verify", False)
    action("finish", False)
    answer.write_text("ready\n", encoding="utf-8")
    action("verify", True)
    action("finish", True)
    print(folder / "evidence/HANDOFF.md")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python replay.py NEW_FIXTURE_DIRECTORY")
    replay(Path(sys.argv[1]).resolve())
