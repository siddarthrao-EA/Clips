# Clips: state (2026-10-08)

## Look of the clips: CHANGED 2026-10-08 (overrides the earlier design decision)

**Every future clip must look like the animated SLUDGE Fig 7.2 video (the house look, decision record section 16), not like the page it came from.** The earlier decision "a clip looks exactly like the page" (record sections 1 and 14) is superseded. Siddarth will keep changing transitions and effects as he audits more clips, so the look is a first version and not final. Reference: `docs/look/sludge_fig72_scene.py`. **Built 2026-10-08 (record sections 17 and 19: the house look and the tidy layout); not yet seen on the real machines.** Watch a real clip in Resolve before treating any motion or effect as settled.

## Where we are

- Figures and the `clips` command work end to end on the real machines (run of 2026-10-06, 17:27: three VaultRAG
  figures drawn, delivered proven, banner shown, clips confirmed good in Resolve).
- The project moved from chat sessions to Claude Code on the Mac after that run. The decision record in this
  folder is Rev 3 from the chats, unchanged. Where it says the repo has 4 commits, it now has 5.

## Built, not yet run on the Surface (2026-10-08, record section 21)

Recognition of card grids and tables from HTML, the approval file (`parts.txt`, `clips approve`), and their drawing. Seen only in a scratch environment on the real Autonomous-HR pages. The first Surface run will show whether the Mac side (opening the file, `clips approve`) works.

## Built, not yet run on the Surface (2026-10-08, record section 23)

`clips redo <project> [clip]`: bulk or single redraw from `redo.txt`; a partial run never deletes clips on the Mac. The rsync line now has `--delete`.

## Scope narrowed (2026-10-08, record section 25)

Design is finalised on SLUDGE, a smaller project. Autonomous-HR specific items (sequence diagrams, state machines, HTML architecture diagram, code blocks, the page-04 simulation) are dropped. The Mac now stays awake during a run.

## Next task

0. **After the rsync below, run Autonomous-HR (`clips 'https://raosiddharthp.github.io/The-Autonomous-HR/'`).** A text file opens on the Mac: delete lines you do not want, save, type `clips approve`. Watch a card grid and the IAM table in Resolve.
1. **Send the code to the Surface and run SLUDGE again** (`git pull` on the Mac, the rsync line in CLAUDE.md, then `clips 'https://raosiddharthp.github.io/SLUDGE/'`). Clips are now in the house look. Watch figures 1, 5, 7, 8, 9 in Resolve and write down what to change in transitions and effects. Check `clips status` Notes for font download and text-fit problems.
2. Siddarth's Autonomous-HR run was drawn in the OLD look (before this build). Run it again when he wants the new look. Re-running replaces files of the same name.
3. Then, in the agreed order: charts that are not SVG, HTML elements (tables, cards, stat strips), the simulation; each needs the house look designed for it. Open: figure titles when the page has no label; pictures embedded as images; the "distinct highlight colour" focus cue.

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
