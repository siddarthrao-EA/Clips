# Clips: state (2026-10-08)

## Where we are

- Figures and the `clips` command work end to end on the real machines (run of 2026-10-06, 17:27: three VaultRAG
  figures drawn, delivered proven, banner shown, clips confirmed good in Resolve).
- The project moved from chat sessions to Claude Code on the Mac after that run. The decision record in this
  folder is Rev 3 from the chats, unchanged. Where it says the repo has 4 commits, it now has 5.

## Next task

**Try the new code on the real machines.** Send it (`git pull` on the Mac, then the rsync line in CLAUDE.md), then:
1. `clips 'https://raosiddharthp.github.io/SLUDGE/'` (one page): watch figures 1, 5, 8 and 9 in Resolve (new diagram reader, section 13). Clip names are now `page01_fig01_system-context` style.
2. `clips 'https://raosiddharthp.github.io/The-Autonomous-HR/'` (11 pages): check the page list it shows before you answer `y` (section 15). The landing page has no SVG, so expect notes and few clips until HTML elements are built.

Then, in the agreed order: charts that are not SVG (item 1), HTML elements such as tables, cards and stat strips (item 2), the simulation (item 4, needs its own design). Open decisions: figure titles (the reader takes the last line before a figure); pictures embedded as images (the HR index embeds its architecture diagram as base64).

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
