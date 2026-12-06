# Project Rules & Environment (Windows 11)

## Platform & Isolation
- Target OS: Windows 11 (x64).
- Strictly isolate all dependencies inside this project directory (`.venv` via `uv`, local `node_modules`, or `vcpkg` manifest mode with `x64-windows-static`). Never install global packages.

## Verification & Quality
- After every ticket/milestone, build the app and verify it launches and runs without crashing via the `bash` tool before committing. No automated unit-test suite is required for this project.
- Never leave `TODO` stubs in production code paths.

## Agent skills

### Issue tracker

Issues and specs live as markdown files under `.scratch/<feature>/` in this repo. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: root `GLOSSARY.md` + `docs/adr/`. See `docs/agents/domain.md`.