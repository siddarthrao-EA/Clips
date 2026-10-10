# Clips

A small tool. Siddarth types `clips <link>` on the Mac; the Surface turns the figures on that web page into silent
Manim clips for DaVinci Resolve and delivers them to `~/Movies/Clips/<page name>/`.

**Read before doing anything, in full:**

1. `docs/decision-record.md`: every decision and measurement. Nothing in it is open except where it says so.
2. `docs/state.md`: where the work stands, the state of the machines, the next task.

## Scope

- Clips is independent. It shares nothing with the Content Factory. Do not read, use or ask about factory files or
  the `factory` command. The HP machine is not used: never connect to it or send it anything.
- **Exception, 2026-10-10:** Siddarth asked for a read-only look at the repos `Content-Factory` and `DataDomine` for design ideas (cards, tables, icons, charts, how content maps to clips). Clips may learn from them and adopt ideas in its own style; no file or code of theirs is used at runtime, and the HP is never touched (record section 35).
- Manim only. HyperFrames is not used (rejected twice). Free and open source parts only.
- If Siddarth's message seems to change the scope written here, ask one short question ("is the plan in
  docs/state.md still the plan?") before anything else. Do not research the other thing first.

## How to work with Siddarth

- Ask, do not assume. Where a choice is his, offer two to four short options and say which you recommend.
- Design before build. Nothing is built or changed until he says the design is final. He does not accept rework.
- One task at a time. Quality over speed.
- Plain English. No em dashes. Short answers.
- For anything about motion or order in a clip, deliver a real clip for him to watch in Resolve before treating
  the choice as settled. He has changed such choices after seeing them.
- Measure before promising an effect. A prediction about heat or speed is a guess until it is measured.
- When he must type something himself, give the exact, complete command, say where it is typed, and add one line
  of why. At most 5 steps, then wait for the real output.

## The machines

- **Mac** (this machine): control only. Repo at `~/repos/Clips` (git; `origin` is `siddarthrao-EA/Clips` on GitHub, branch `main`). The home folder is
  `/Users/raakshus.` with the full stop. Manim and FFmpeg are installed here but clips are never drawn here.
- **Surface** (`ssh -n surface`): all drawing. Surface Laptop 2, i5-8250U, 7.2 GB memory, processor only.
  Code at `~/repos/Clips` (a plain copy, no git), Python at `~/clips-env/bin/python`, work at `~/clips-work/`.
  The browser (Playwright, Chromium) is in `~/measure-env`, apart from Manim. Firefox was removed.

Rules for the Surface, all from measurements in the decision record:

- Never change the turbo setting, the lid setting or the cool-down guard. Never use `sudo` there without asking.
- One heavy job at a time. Never start a render while `clips status` shows a run is active. Gemma and Manim never
  run together.
- Every SSH call uses `ssh -n`, except one that needs a password or pipes a file in.
- Ask before deleting anything on the Surface outside `~/clips-work/<name>/work` and `ready`.

Ask before deleting or replacing anything in `~/Movies/Clips/` other than through the `clips` command.

## Commands

- Redraw clips of a finished project: `clips redo <project>` (writes then reads `~/Movies/Clips/<project>/redo.txt`), or `clips redo <project> <clip>` for one. A partial run never deletes clips on the Mac (record section 23). A redo line can carry edits after the clip name, each as a `|` field: `hide kicker, subline, source`, `highlight "Relationship Map"`, `fill`, `size +1 "Governance", "Risk & Cost"`, `scale 120%`, `text +2` (record sections 28 and 29, grammar in `clips/edits.py`). They apply to that redraw only. **Every clip of every project already gets the defaults in `defaults.txt`** (record section 32): no kicker, subline or source; drawings with 48 px margins and labels 1 px bigger; tables 120% with cell text 2 px bigger. To change a default, change `defaults.txt` and say so in the record.
- Stop the active run: `clips kill` (asks first; `clips kill -y` does not). It ends the run and the Manim and ffmpeg it started on the Surface, keeps the clips already drawn, and touches nothing on the Mac (record section 27). Never use `pkill -f` with a plain pattern over SSH: it matches its own command; write `[c]lips.run`.
- Start a run: `clips <link>` (a link with `?` or `&` inside single quotes). Follow it: `clips status` and
  `tail -8 ~/Movies/Clips/clips.log`. A run of VaultRAG takes about ten minutes.
- Test page: `https://raosiddharthp.github.io/VaultRAG/` (page name `vaultrag`).
- Send code to the Surface, after committing:
  `rsync -a --delete --exclude .git ~/repos/Clips/ surface:repos/Clips/`
- Check a figure fast on the Surface by drawing only its last frame:
  `ssh -n surface 'cd ~/repos/Clips && CLIPS_PAGE=$HOME/clips-work/vaultrag/page.json CLIPS_FIGURE=figure-01 ~/clips-env/bin/python -W ignore -m manim render -s --resolution 1920,1080 --media_dir /tmp/chk -v ERROR -o f01 clips/draw_figure.py Figure'`
  then copy the picture to the Mac to look at it, and delete `/tmp/chk`.

## Code rules

- Python on the Surface is 3.12 with Manim 0.21.0. Do not add a package without asking.
- `bin/clips` is zsh. Write `"${HOST}:path"`, never `"$HOST:path"`: zsh reads `:c` and similar as a modifier
  and silently changes the text. A syntax check does not catch this; only a real run does.
- The look of a clip is the house look (decision record section 16, reference `docs/look/sludge_fig72_scene.py`), which overrides the old rule of looking like the page. It is a first version: Siddarth will change transitions and effects. The drawer in `clips/draw_figure.py` draws it (built 2026-10-08, record section 17).
- Motion values are the constants at the top of `clips/draw_figure.py` (`MOTION`, `SIM`, `INTRO`, `PROFILES`, `CALLOUTS`, `STATEMENT`, `SEQUENCE`, `STORIES`, `CHAIN`, `FOCUS`). They are approved. Do not change them
  without a new approval on a real clip.
- The model (Gemma) never writes Manim code. It only fills tested templates.
- Commit each finished change with a plain message and push it to `origin main` (Siddarth said so on 2026-10-08). After a push from outside the Mac, he runs `git pull` there before changing anything.

## Keeping the record

When a decision is made or a measurement taken, change `docs/decision-record.md` in the same commit. At the end
of a session, bring `docs/state.md` up to date. Git keeps the history, so there are no more "Rev" copies.
