# Clips: state (2026-10-09)

## Look of the clips

**Every clip looks like the animated SLUDGE Fig 7.2 video (the house look, decision record section 16).** Siddarth will keep changing transitions and effects as he audits more clips, so the look is a first version and not final. Reference: `docs/look/sludge_fig72_scene.py`. Drawer: `clips/draw_figure.py`.

## Where we are (2026-10-09)

Confirmed by Siddarth on the real Mac and Surface, in Resolve (SLUDGE, 34 clips; the house look, the tidy layout, card grids and tables, the approval list, and the edits below): "Reviewed all clips, happy with the result."

- **Run:** `clips <link>` (all pages of a project, a list of parts to approve in `parts.txt`, then `clips approve`).
- **Control:** `clips status`, `clips kill` (stops the run, keeps finished clips), `clips redo <project> [clip]` (bulk or single redraw from `redo.txt`; never deletes clips on the Mac).
- **Edits on a redo line** (confirmed good on three clips): `hide kicker, subline, source`, `highlight "Words"`, `fill`, `size +1 "Text"`, `scale 120%`, `text +2`; grammar in `clips/edits.py`; record sections 22, 28 and 29. They apply to that redraw only.
- **Defaults for every clip (2026-10-09, record section 32):** `defaults.txt`: no kicker, subline or source; drawings 48 px margins, labels +1 px; tables 120%, text +2 px. Built and tested in a scratch environment; not yet seen on the real machines. Old clips keep their old look until redrawn.
- **Labels covered by a bar** go onto two lines in every clip (record section 29).
- **The Mac stays awake during a run** (`caffeinate`, record section 25). Not seen to matter yet.
- **Copies cannot hang** (keep-alive and timeouts, record section 24).

## The Surface's Wi-Fi (record section 26)

The Surface's Wi-Fi chip (Marvell, `mwifiex_pcie`) collapsed to about 11 Mbit/s on 2026-10-08 and copies crawled. A reboot of the Surface cured it. It may come back. **Check before a long run:** `time (ssh -n surface 'head -c 5000000 /dev/zero' | wc -c)` should take a few seconds; 30 s or more means a reboot (`ssh -t surface 'sudo reboot'`, asks for the Surface's password). Keep the Surface on the open shelf, lid open. If it recurs, the next step is turning Wi-Fi power saving off, which needs `sudo` and Siddarth's go-ahead. Clear files are 100 to 150 MB each; the idea of sending the small lossless master and making the ProRes on the Mac (about 4 times less to copy) was measured and declined: one machine does the work of a clip.

## Standardising the clips by content type (from 2026-10-10, record sections 35 and 36)

Siddarth and Claude go one content type at a time. Done and approved so far: the project intro (section 37), the user profiles as two clips with role icons (sections 38 and 39), the simulation (section 34). All were drawn in a scratch environment; none has been drawn by the Surface yet. Approved: the statement with its supporting figure (section 41) and the section clip of table, statement and figure (sections 42 and 43). In review: the failures clip of call-outs (section 40). Approved: Cost of Non-Compliance as one section clip (sections 44 and 45). Approved: User Stories (sections 46 and 47). Approved: Proposed Design as one chain clip (sections 47 to 49); Simulation stays as it is. Approved: Success Metrics (sections 49 and 50). Skipped for now: ADRs and Objection Handling (section 50). Approved: Cost Analysis (sections 50 and 51). Skipped for now: Roadmap. In review: Stakeholder Deck in the simulation's style (section 52). The rules the source page must follow are in `docs/source-document-structure.md`. Next: numbers, other card sets, tables, charts and timelines, process steps. The proposed closed list is in section 35; navigation, footers and buttons are left out by rule.

## Open (nothing decided unless it says so)

1. **Fixed 2026-10-09 (section 31):** a character no font can draw (an emoji) no longer stops a clip; it is left out and noted.
2. **SLUDGE:** all 11 SVG figures are drawn (closed, section 31). **The simulation (sections 33 and 34): designed, built and approved as presented (2026-10-09); not yet drawn by the Surface.** Open: charts that are not SVG; pictures; figure titles when a page has no label.
3. **Colour:** SLUDGE has 8 colour groups, the palette has 6, so two groups share a colour. A design question.
4. **Edits are defaults now (section 32):** the ones he gave are in `defaults.txt` for all clips; per-clip `highlight` stays on a redo line; no way to bring a hidden part back (his decision).
5. **Not built:** `hide` for the headline or anything inside the diagram; `fill` on card grids; `size` on cards and tables; a "keep my edit" mark.
6. Dropped with the narrowing to SLUDGE (section 25): sequence diagrams, state machines, HTML architecture diagrams, code blocks, the page-04 simulation of Autonomous-HR.
7. The "distinct highlight colour" focus cue (not built). The broken `page-11.html` link on the Autonomous-HR site is his page's, not Clips'.

## State of the machines

- **Surface:** turbo off (service enabled; checked 2026-10-09 after the restart); lid setting installed; `~/clips-env` (Manim 0.21.0); fonts in `~/.local/share/fonts/clips`; `~/repos/Clips` (plain copy, kept to the latest files by `rsync --delete`); `~/clips-work/<project>/` per project (`pageNN.json`, `status.json`, `run.log`, `parts.txt`, `redo.txt`, `ready`); IP 192.168.0.206 (not yet reserved in the router, so it may change); the Mac's ssh config uses that address with `HostKeyAlias raakshus-surface.local`.
- **Mac:** `~/repos/Clips` (origin `siddarthrao-EA/Clips`); clips at `~/Movies/Clips/<project>/` (`sludge` 68 files, `the-autonomous-hr` 88 files from the abandoned run); log `~/Movies/Clips/clips.log`; `~/Movies/Clips-before/` may hold copies he made to compare.

## Lessons so far

1. A command given without its `ssh -n surface '...'` wrapper runs on the Mac. Say where every command runs.
2. `ollama run` over SSH without `-n` waits silently for input.
3. Fewer threads did not lower the temperature; turbo was the cause. Measure first.
4. Siddarth chose an assembly order, then changed it after seeing the clip. Show a clip first.
5. Output he pastes often includes earlier output above the new part. Read which commands actually ran.
6. In zsh, a remote path with `*` must be quoted.
7. An opening message about HyperFrames and the factory was taken as a change of scope. It was not.
8. Asking to see the `factory` script was refused: Clips is independent.
9. `pkill -f "pattern"` over SSH kills its own command; write `[c]lips.run`.
10. A healthy ping to the router does not prove a healthy link; time a 5 MB transfer.
11. A scratch test without the house fonts gives different text widths; test with the real fonts.


## End of the design session of 2026-10-10 (what is next)

- **Everything designed in this session is in `main`** (decision record sections 35 to 52, `docs/source-document-structure.md`). None of the new clips (intro, profiles, call-outs, statements, section clips, stories, chain, success metrics, cost analysis, deck) has been drawn by the Surface yet; all were checked in a scratch environment with the real fonts.
- **Next task:** a full SLUDGE run on the real machines. Before it: pull on the Mac, send the code to the Surface, check the Wi-Fi with the 5 MB test (record section 22 area), and add three attributes to the SLUDGE page: `data-clip="statement"` on the "Read twice" and "Combined exposure estimate" call-outs of section 05, and `data-clip="text"` on the "Override rate..." paragraph of section 09. Without them sections 05 and 09 give a beats clip and separate clips.
- **Not tested at all:** `run.py` end to end with the new clip kinds (the approval list `parts.txt`, naming, collecting), the time and heat of the long clips on the Surface (stories 58 s, chain 60 s, deck 49 s), the ProRes master of those clips.
- **Still open:** Roadmap, ADRs and Objection Handling (no designed clip), 28 px minimum text rule against Clips' 14 to 20 px, the Surface Wi-Fi may degrade again, the constants of `CHAIN` locked, `DECK`, `STORIES` locked, `SEQUENCE` locked, the Stakeholder Deck and Success Metrics motion to be confirmed on the Surface.
