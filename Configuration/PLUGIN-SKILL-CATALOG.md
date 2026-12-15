# Plugin and skill names

A names-only reference for collaborators. This describes what was discoverable in the Windows Codex/ChatGPT setup when checked. Discoverable does not mean enabled, signed in, or tested. This is not an installer or a complete inventory of every client or project.

## Start here: document tools

| What you need | Plugin to look for | Skill name | What it does |
| --- | --- | --- | --- |
| PDF (.pdf) | PDF (`pdf`) | `pdf` | Read, extract, create, render and verify PDFs. |
| Word (.docx) | Documents (`documents`) | `documents` | Create, edit and review Word files; render pages for a visual check. |
| Spreadsheets (.xlsx, .csv) | Spreadsheets (`spreadsheets`) | Spreadsheets; `excel-live-control` for a connected Excel desktop session | The main skill handles files; the live skill works with a workbook already open in Excel. |
| Slides (.pptx) | Presentations (`presentations`) | Presentations | Create and edit slide decks. |
| Templates | Template Creator (`template-creator`); OpenAI Templates (`openai-templates`) | `template-creator`; `artifact-template-*` | Turn a reference into a reusable template, or choose a bundled template. |
| Google-native files | Google Drive (`google-drive`) | `google-drive`, `google-docs`, `google-sheets`, `google-slides`, `google-drive-comments` | Work with Google-native files using your own connection. |

The file and Google-native rows are separate: use Documents for a standalone Word file and Google Docs for a native Google document.

## Other plugins observed

- Engineering: `github`, `codex-app-tools`.
- Browser and desktop: `browser`, `chrome`, `computer-use`.
- Visuals and media: `visualize`, `video-tool`.
- Workspace and collaboration: `pages`, `sites`, `slack`, `gmail`, `google-calendar`, `google-contacts`, `plugin-management`.
- Other: GSC Wizard SEO Analysis; `work-pets`.

## Skills by scope

- Codex built-in or plugin-provided: `skill-creator`, `skill-installer`, `openai-docs`, `review-agent`, `desktop-review`, `create-statusline`, `match-settings-to-the-task`, `imagegen`, `computer-use`, `visualize`, `video-understanding`.
- User-level names seen on disk: `developing-with-streamlit` (shared and Claude Code skill folders); `damai-ticket-assistant` (shared skill folder). These are name sightings only; loaded status, source and portability were not verified. No skill bodies were copied.
- Kit-local: `SKILL.md` in this archive guides the device setup checks. It is included as a reference, not installed into an app.
- Not inventoried: project-level skills and rules, Claude Code's complete plugin list, and Grok or DeepSeek harness plugins.

On another device, look up each name in that app's own catalog and verify its publisher. For the document tools, start with a disposable PDF and DOCX and confirm you can read and render them. A listed name alone doesn't establish that the feature works on that device. No credentials, account exports or private configuration are included.
