# Pet Beds | Device setup checker

See the [plugin and skill catalog](PLUGIN-SKILL-CATALOG.md) for names, starting with PDF and Word.

This kit helps collaborators compare their environment with the shared [reference profile](REFERENCE-PROFILE.md). It is a diagnostic, not a machine image, installer, or account export. Extract the entire ZIP to an approved folder before running anything. On a shared machine, run from your own approved workspace with your own account.

| Where the terminal runs | Entry point (from the extracted folder) | Prerequisite |
|---|---|---|
| Windows | `pwsh -NoProfile -File ./Check-Windows.ps1` | PowerShell 7, permitted by machine policy |
| macOS (Apple Silicon or Intel) | `sh ./check-macos.sh` | A trusted Python 3 on PATH, plus the system shell |
| Linux (including inside WSL) | `sh ./check-linux.sh` | A trusted Python 3 on PATH, plus the system shell |
| iOS/iPadOS, Android, ChromeOS | [Platform guide](PLATFORMS.md) | No kit-native mobile runner |

Do not change execution policy to run this kit. If a prerequisite is absent, record it and ask the lab administrator what is supported. Do not install tools just to make the report green.

## Compare results without sharing machine details

Windows: `pwsh -NoProfile -File ./Check-Windows.ps1 -Profile Personal -WorkspaceRoot "E:\Agent Work" -ProjectRoot "F:\Projects\Demo" -Format Json`

macOS (use the Linux entry point on Linux): `sh ./check-macos.sh --profile Personal --workspace-root "$HOME/Agent Work" --project-root "$HOME/Projects/Demo" --json`

The paths above are examples. Supply only approved local directories; do not point this at network shares or synced mounts. Without paths, both fields are reported as NotSpecified. Lab is the default; Personal changes the report label, not the permissions or behavior. The checker does not install anything, make web requests, execute detected tools to check versions, sign in, or modify settings. It looks up commands in the current shell environment, not across the whole machine. On Windows it can read file or adjacent npm metadata; on Unix a command match is intentionally Unverified, not a verified version. NotOnPath is not proof that a package is absent. Both outputs omit absolute paths. Review output before sharing.

A useful handoff has an exact clean project revision, the actual project interpreter (which may differ from the checker), one offline check with expected and observed output, and one next action. Open the project/worktree itself before running the check. An inventory match is not project parity.

Coverage: Git, Node, Python, Codex CLI and Claude Code; winget is Windows-only. For ChatGPT desktop, Grok or DeepSeek, first identify the exact client/harness, then verify its documented installation route, version and plugins manually. No account or plugin status is inferred from PATH.
