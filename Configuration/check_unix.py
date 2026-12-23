"""Check the current shell, not installed packages or remote project state."""
import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import sys

ROOT = Path(__file__).resolve().parent
TOOLS = {"git":"git","node":"node","python":"python3","codex":"codex","claude":"claude","winget":None}
MANUAL = ["desktop app and sign-in", "plugin source, scope and permissions",
          "project interpreter and lockfile", "lab policy"]


def folder(value):
    if not value:
        return "NotSpecified"
    if not value.startswith("/") or value.startswith("//"):
        return "NonlocalPath"
    try:
        return "Exists" if stat.S_ISDIR(Path(value).stat().st_mode) else "NotAFolder"
    except (FileNotFoundError, NotADirectoryError):
        return "Missing"
    except (OSError, ValueError):
        return "Unverified"


def report(platform, profile, workspace, project):
    data = json.loads((ROOT / "tools.json").read_text(encoding="utf-8"))
    rows = data["tools"]
    if data["schema"] != 2 or len(rows) != len(TOOLS) or {r["id"]:r["unix"] for r in rows} != TOOLS:
        raise ValueError("Unexpected manifest")
    tools = []
    for row in rows:
        cmd = row["unix"]
        paths = [p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(p)]
        found = bool(paths and cmd and shutil.which(cmd, path=os.pathsep.join(paths)))
        status = "NotApplicable" if cmd is None else "Unverified" if found else "NotOnPath"
        evidence = "Windows only" if cmd is None else "PATH match; version not run" if found else "absolute PATH entries checked"
        tools.append(dict(tool=row["id"], command=cmd, status=status, version=None,
                          minimum=row["minimum"], evidence=evidence))
    return dict(schema=2, platform=platform, profile=profile, mode="check-only",
                workspace=folder(workspace), project=folder(project), tools=tools, manualChecks=MANUAL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("macos", "linux"))
    parser.add_argument("--profile", choices=("Lab", "Personal"), default="Lab")
    parser.add_argument("--workspace-root")
    parser.add_argument("--project-root")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if sys.platform != {"macos":"darwin","linux":"linux"}[args.platform]:
        parser.error("Use the entry point for the operating system running this shell.")
    out = report(args.platform, args.profile, args.workspace_root, args.project_root)
    if args.json:
        print(json.dumps(out))
    else:
        print(f'{out["profile"]} ({out["platform"]}, check-only). Workspace: {out["workspace"]}; project: {out["project"]}')
        for row in out["tools"]:
            print(f'{row["tool"]:8} {row["status"]:15} {row["evidence"]}')
        print("Not verified: " + "; ".join(MANUAL))


if __name__ == "__main__":
    main()
