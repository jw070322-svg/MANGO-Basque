# Verification
- Native Windows, PowerShell 7.7.0: tested the shipped entry point on paths with spaces, an absent folder, JSON redaction, and a byte-identical repeat.
- Native Linux (cloud), Python 3.12.16: five automated tests passed, including a missing command, an unreadable path, an extracted path with spaces, and proof a fake Git command was detected but never executed. The shipped entry point also ran successfully.
- macOS: launcher passed shell syntax check and shares the tested Unix checker; no native macOS run yet. WSL, ChromeOS and a clean lab account were not tested.
- iOS/iPadOS and Android are reference-only. This kit does not test local apps or account access.