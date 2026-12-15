# Platform notes

- **WSL:** Run the Linux checker inside the intended distribution; it reports that shell's PATH, which may include inherited Windows launchers. Run the Windows checker separately to inspect the Windows side. Neither result proves the other environment is ready.
- **macOS:** Use the same checker on Apple Silicon and Intel. Verify the actual runtime and architecture for your project separately, especially if multiple installations exist.
- **Linux:** Use your lab's approved install sources if anything is missing. This kit does not assume a specific package manager or distribution.
- **ChromeOS:** If Linux development is enabled and allowed, use the Linux checker inside that container. The checker does not inspect the ChromeOS host. Otherwise use an approved remote or cloud workspace.
- **iOS/iPadOS and Android:** Read the reference profile and use your approved browser/app or remote workspace. Run the checker on the machine that actually hosts the project. No native phone/tablet installer or script support is claimed by this kit.
- **Other or managed systems:** Keep the profile as a reference. Use an approved supported workspace for checks; do not bypass restrictions or assume tools shown in a web UI exist on the host.
