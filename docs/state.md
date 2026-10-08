# Clips: state (2026-10-08)

## Look of the clips: CHANGED 2026-10-08 (overrides the earlier design decision)

**Every future clip must look like the animated SLUDGE Fig 7.2 video (the house look, decision record section 16), not like the page it came from.** The earlier decision "a clip looks exactly like the page" (record sections 1 and 14) is superseded. Siddarth will keep changing transitions and effects as he audits more clips, so the look is a first version and not final. Reference: `docs/look/sludge_fig72_scene.py`. Do not build or change the look without asking about the open points in section 16, and watch a real clip in Resolve before treating any motion or effect as settled.

## Where we are

- Figures and the `clips` command work end to end on the real machines (run of 2026-10-06, 17:27: three VaultRAG
  figures drawn, delivered proven, banner shown, clips confirmed good in Resolve).
- The project moved from chat sessions to Claude Code on the Mac after that run. The decision record in this
  folder is Rev 3 from the chats, unchanged. Where it says the repo has 4 commits, it now has 5.

## Next task

1. **Siddarth is running the new code on the real machines** (SLUDGE, then The-Autonomous-HR; see the steps in the last handoff: `git pull`, rsync to the Surface, `clips '<link>'`). Those clips are drawn in the OLD look (exactly like the page), because the house look is not built yet.
2. **Design the house look for the drawer** (decision record section 16, "Not yet designed"): where the key, labels, callout, kicker and source line come from; how a box gets its colour; what the focus effect highlights; how the look reaches tables, cards, charts and the simulation; what the transparent file carries. One question at a time; build only when he says the design is final.
3. Then, in the agreed order: charts that are not SVG, HTML elements (tables, cards, stat strips), the simulation. Open: figure titles (the reader takes the last line before a figure); pictures embedded as images.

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
