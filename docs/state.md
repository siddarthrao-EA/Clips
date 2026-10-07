# Clips: state (2026-10-06)

## Where we are

- Figures and the `clips` command work end to end on the real machines (run of 2026-10-06, 17:27: three VaultRAG
  figures drawn, delivered proven, banner shown, clips confirmed good in Resolve).
- The project moved from chat sessions to Claude Code on the Mac after that run. The decision record in this
  folder is Rev 3 from the chats, unchanged. Where it says the repo has 4 commits, it now has 5.

## Next task

By the agreed order: **the templates** for what is not a figure (title, number card, timeline, bar chart,
comparison, table reveal). Confirm with Siddarth that this is what he wants before starting.

It is a design task first. Nothing about the templates is decided beyond the list of six and the motion standard
(decision record, section 3). To ask, not assume: what each template shows and in what order it assembles; what
data each takes; fonts and colours when the page gives none; how a template clip is named. Inter is not installed
on the Surface and the templates were expected to need it.

## Small open check

Font download from a page's own link has not been seen to work on a fresh font. One command settles it:
`ssh -n surface 'ls -la ~/.local/share/fonts/clips'`. Files dated 2026-10-06 with names like
`IBMPlexMono-400-normal.ttf` mean the download works; then correct section 10 of the decision record.

## State of the machines

- **Surface:** turbo off (service enabled); lid setting installed; `~/clips-env` (Manim 0.21.0); `uv` at
  `~/.local/bin/uv`; fonts in `~/.local/share/fonts/clips` (IBM Plex Mono Regular and Bold, DM Serif Display);
  `~/repos/Clips` (plain copy); `~/clips-work/vaultrag/` with `page.html`, `page.json`, `status.json`, `run.log`
  and an empty `ready`; `~/clips-work/current`. `~/clips-test/chain.py` is an early test and can be deleted.
- **Mac:** `~/repos/Clips`, no remote. `~/.zshrc` puts `~/repos/Clips/bin` on the path. Clips at
  `~/Movies/Clips/vaultrag/` (6 files), the log at `~/Movies/Clips/clips.log`, early tests at
  `~/Movies/Clips/test/`. `Clips.zip` to `Clips-5.zip` in `~/repos` can be deleted.

## Lessons so far

1. A command given without its `ssh -n surface '...'` wrapper runs on the Mac. Say where every command runs.
2. `ollama run` over SSH without `-n` waits silently for input.
3. Fewer threads did not lower the temperature; turbo was the cause. Measure first.
4. Siddarth chose an assembly order, then changed it after seeing the clip. Show a clip first.
5. Output he pastes often includes earlier output above the new part. Read which commands actually ran.
6. In zsh, a remote path with `*` must be quoted.
7. An opening message about HyperFrames and the factory was taken as a change of scope. It was not.
8. Asking to see the `factory` script was refused: Clips is independent.
