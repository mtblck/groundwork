# groundwork

A Claude Code plugin: skills for making a game. Each lives in `skills/<name>/SKILL.md`, with scripts beside it.

## Commands
- `claude plugin validate .` (CI runs it)
- `for t in skills/*/tests/test_*.py; do python $t; done` (needs `bpy`, Pillow and numpy; under a minute). `speed-check`'s own test also needs Godot 4, named in `GODOT`, and a screen or `xvfb-run -a`. CI has neither, so it is skipped there

## Rules
- Keep a skill to a page or two. A rule earns its place by having fixed a real mistake, so say what went wrong.
- Prices, model names and limits go out of date. Give the date they were checked.
- Skills never spend credits or money by themselves. They say what a step costs and wait for a yes.
- Keep any one game's names, art and plans out of here; they belong in that game's repository.
- Copy text or code only from MIT, Apache-2.0 or BSD work. From anything else, take the idea and write it fresh. Record both in `NOTICE`.
- Bump `version` in `.claude-plugin/plugin.json` when a skill changes, or installed copies keep the old one.
