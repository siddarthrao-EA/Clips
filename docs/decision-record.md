# Clips: Decision Record, Rev 3 (2026-10-06, `clips` command working end to end)

**Scope:** a small tool, separate from the Content Factory and sharing nothing with it. The Mac gives a web page link; the Surface turns everything worth showing on that page into separate silent Manim clips for DaVinci Resolve. The HP is not involved. HyperFrames is not used (raised again on 2026-10-06 and rejected again: Manim only).

**Status:** figures and the `clips` command are built, tested and confirmed on the real machines. The rest of the design is final but not built. This record replaces Rev 2.

**Changed since Rev 2:** sections 2 (four rows), 6 (one line), 7, 8, 9, 10, and the new sections 5a and 5b.

---

## 1. What a clip is

- **Silent.** No audio track.
- **Step-by-step assembly.** Every clip builds its design piece by piece and ends on a hold of the finished design.
- 1920 x 1080, 25 frames per second. Length is set by content.
- Two files per clip: `<name>_solid.mp4` (H.264 on the page's background colour) and `<name>_clear.mov` (ProRes 4444, transparent). **Confirmed transparent in Resolve 21.1 free.**
- ~~Looks like the page: colours and fonts are read from the page's own style sheet.~~ **Superseded 2026-10-08 by section 16** (the house look). Original text: colours and fonts are read from the page's own style sheet. A font that is not free is replaced by the closest free one and reported.
- No typeset maths formulas. LaTeX is not installed.

## 2. Decisions

| Item | Decision |
|---|---|
| Control | Mac, command `clips`, over `ssh -n surface` |
| Compute | Surface only, processor only |
| Source | Always a web page link; the whole page |
| **SVG figures** | **Redrawn exactly from the page's own code (positions, colours, text). No template, no model** |
| Everything else | Tested Manim templates, drafted by `gemma4:e4b` (thinking off, one section per request). The model never writes Manim code |
| Approval | A text file per page opens on the Mac. Siddarth edits or deletes lines, then runs `clips approve` |
| Several pages | Waiting list: draft all pages, approve once, render all. **Until it is built, a second link during a run is refused with a message** |
| Delivery | Each clip is copied to the Mac as soon as it is drawn, the copy is proven, then the Surface copy is deleted. **The Surface draws the next clip only after that** |
| Mac folder | `~/Movies/Clips/<page name>/` |
| **Page name** | **Always from the link: its last part, in lower case. If the link has no last part, the first part of the site name. No override** |
| **Same page again** | **The new clips replace the old ones of the same name** |
| Python on the Surface | `~/clips-env`, Python 3.12.14 through `uv`, Manim 0.21.0 |
| Code | Repo `Clips`. On the Mac at `~/repos/Clips` (git, 4 commits), on the Surface at `~/repos/Clips` (plain copy by rsync). **Not on GitHub yet** |

## 3. Motion standard (approved on test clips, 2026-10-06)

| Piece | Motion |
|---|---|
| Title | Fades in with a small downward settle, 1.3 s, starts at once and settles gently |
| Box | Pure fade, no slide. Parts arrive in order (outline, then each text), each part 1.18 s with a soft start and end, each starting 35% into the one before. A box with a label and one text takes 2.0 s |
| Arrow | Grows from its start, 0.9 s, soft start and end. Dashed arrows are drawn along their length |
| Loose labels | Same fade as box parts |
| Final hold | 3.0 s |

Rejected on the way: 0.7 s steps ("jerky"); boxes that start fast and slide in ("blurting").

## 4. Order of assembly in a figure (final)

1. Boxes keep the order of the figure's code.
2. **Each arrow appears just before the box it leads to**, wherever it sits in the code. An arrow pointing back to an earlier box appears straight after the box it leaves.
3. A label sitting on an arrow (within 20 figure units of its line) travels with the arrow.
4. Notes not on an arrow, and free curves, stay where the code has them.
5. A text belongs to a box when it follows that box's rectangle in the code and lies inside it.

## 5. How a clip is made

- The figure is drawn **once** by Manim as a lossless transparent master. Both files are made from that master with FFmpeg, so they are frame-identical.
- Solid: the master laid over the page's background colour, `libx264 -crf 16`.
- Transparent: `prores_ks -profile:v 4444 -alpha_bits 8 -qscale:v 9`. About 3.3 MB per second of clip (73 to 231 MB for the three VaultRAG figures).
- Manim's scratch files are deleted after each clip.

## 5a. The `clips` command (decided and built 2026-10-06)

| Point | Decision |
|---|---|
| Commands | `clips <link>` starts a run. `clips status` shows it. Nothing else; `clips stop` was offered and not asked for |
| Where it lives | `bin/clips` in the Clips repo, a zsh script. Found through one line in `~/.zshrc` that adds `~/repos/Clips/bin` to the path |
| Where the run lives | On the Surface, detached from the SSH call, so the Mac sleeping or leaving the network cannot kill a drawing in progress |
| Mac asleep or away | **The Surface pauses.** It starts the next figure only when its hand-over folder is empty. No time limit on the wait |
| Who talks to whom | Only the Mac calls the Surface. The Surface never calls the Mac |
| Collector | A background process on the Mac, started by `clips`. Every 15 s it asks the Surface what is ready. If it is not running while a run is active, `clips status` starts it again |
| Notifications | One banner at the end of a run, and one at once if something fails or stops. Not one per clip |
| Replacing | A new clip overwrites the old one of the same name on arrival. Clips of figures no longer on the page are removed only at the end of a successful run. A figure that failed keeps its old clip |
| Failures | A failed figure is reported and the run continues. If the Surface cannot cool down, the run stops and reports |
| Log | `~/Movies/Clips/clips.log` on the Mac. On the Surface, `~/clips-work/<name>/run.log` |

## 5b. How delivery is proven

- A clip's two files are made in a work folder. Only when both are complete are they moved to `~/clips-work/<name>/ready/`, and a list of their SHA-256 checksums (`<figure>.ok`) is written last. The Mac acts only on a clip whose list exists, so it never sees a half-written file.
- The Mac copies the folder into `~/Movies/Clips/<name>/.incoming/`, checks both files against the list, moves them into place, and only then tells the Surface to delete its copy.
- A copy that does not match is thrown away and copied again; the Surface keeps waiting. Three misses in a row raise a banner (one miss is normal after the Mac wakes).
- At most one finished clip is ever on the Surface.

## 6. Hardware rules for the Surface (measured, 2026-10-06)

- Surface Laptop 2, i5-8250U, 7.2 GB memory, 4 GB swap, Ubuntu 26.04.1. Connection name on the Mac: `surface`.
- **Turbo is permanently off** (`/etc/systemd/system/no-turbo.service`, enabled). Turbo was the cause of the heat: peaks fell from 71 to 82 °C to 45 to 51 °C. Cost: rendering takes about 2.3 s per second of clip instead of 1.0; Gemma writes 5.2 tokens per second instead of 6.6.
- **Lid closed keeps running on mains only** (`/etc/systemd/logind.conf.d/clips-lid.conf`, `HandleLidSwitchExternalPower=ignore`). On battery a closed lid still means sleep. Measured closed: 47, 49, 48 °C, the same as open. Keep the hinge edge clear and the charger connected.
- **Cool-down guard:** a clip starts only below 60 °C; if not cool after 10 minutes the run stops and reports. With turbo off it has never had to wait.
- **Conversions use 2 threads.** Open item: settle by one measurement (2 threads against all threads), not by guess.
- Gemma and Manim never run together. `gemma4:e4b` loaded leaves 1.4 GB free (5.8 GB used, swap untouched, context 4,096). Manim peaks near 660 MB.
- Every SSH call uses `-n`, except ones that need a password (`-t`) or pipe a file in. The `clips` command also uses `BatchMode=yes` and a 10 s connection limit.

## 7. Measured on VaultRAG (turbo off)

Drawing, run through the `clips` command on 2026-10-06 (the same as Rev 2 within 2 s):

| Figure | Steps | Clip | Render | Peak memory | Peak |
|---|---|---|---|---|---|
| Figure 1, failure chain | 6 boxes, 5 arrows, notes | 27 s | 62 s | 660 MB | 45 °C |
| Figure 2, architecture | 16 boxes, 7 arrows, curve | 51 s | 124 s | 660 MB | 48 °C |
| Figure 3 in the tool's numbering (Figure 6 on the page), deployment flow | 4 boxes, 3 arrows, 3 labels | 25 s | 64 s | 660 MB | 46 °C |

The whole run, from the command to the final banner: **9 min 23 s** (17:27:04 to 17:36:27). Drawing was 4 min 10 s of that. The rest is the hand-over: checksum on the Surface, copy, checksum on the Mac, and up to 15 s of waiting for the collector's next look. From the log, roughly 77 s for figure 1 (this includes downloading and reading the page), 151 s for figure 2, 68 s for figure 3. No cool-down waits.

## 8. Built

- `clips/read_page.py`: theme (background, text colour, body and heading fonts, the Google Fonts link) and SVG figures, with the arrow ordering of section 4.
- `clips/draw_figure.py`: the exact redraw. Motion values of section 3 are constants at the top.
- `clips/render.py`: one master per figure, both output files, heat guards, one line of measurements per clip. **New:** the hand-over folder, the checksum list, and the wait until the Mac has collected. Running it by hand without a hand-over folder still works as before.
- **`clips/run.py` (new):** the Surface side of the command. `start` (refuses while a run is active), `status`, `poll` (for the collector), `collected` (deletes a proven clip). Downloads the page, fetches the fonts from the page's own Google Fonts link into `~/.local/share/fonts/clips`, reads, draws. Keeps `~/clips-work/<name>/status.json` and `~/clips-work/current`.
- **`bin/clips` (new):** the Mac command and its collector.

## 9. Not built, in agreed order

1. Templates for what is not a figure: title, number card, timeline, bar chart, comparison, table reveal. (Chain and layered architecture are only needed for pages whose figures are not SVG.) **Next.**
2. Gemma drafting, the Python check that every number and label is on the page, and the approval file with `clips approve`.
3. The waiting list.
4. The GitHub repo. Ask how the other two repos are connected (the Mac's SSH settings have a `github-ea` name); do not guess.

## 10. Unproven or open

- **Font download from a page's own link.** It raised no problem on the real run, but VaultRAG's fonts were already on the Surface, so a fresh download has not been seen to work. First page with different fonts will show it. If it fails, the run continues with installed fonts and says so under Notes.
- **Replacing a font that is not free by the closest free one** (section 1) is not built. Today the run only reports a font the clips need that is not installed.
- **Hand-over time.** It is about as long as the drawing. Not known how it splits between checksums and the network. Measure before changing anything.
- **Mac sleep during a real run** has not been tried on the real machines. The pause was tested in the chat by killing the collector: the Surface finished its figure and waited, and `clips status` restarted the collector.
- A link containing `?` or `&` must be typed inside single quotes, or zsh stops the line.
- The quality and speed of Gemma's drafts (estimate 45 to 90 minutes for a page like VaultRAG with turbo off).
- Whether a context of 4,096 tokens is enough for the longest sections.
- The reader on any page other than VaultRAG. SVG shapes it does not draw yet (circles, polygons, images) are listed per figure as `not drawn` and now appear under Notes in `clips status`.
- Figures that are plain images: no rule yet.
- The transparent file reports its pixel format as 12-bit (`yuva444p12le`). It was like this before this session and Resolve accepts it; noted only so nobody is surprised.

## 11. Known page issue, not a tool fault

In Figure 6 of the page the label "same code, swapped endpoint" is wider than the gap it sits in, so the fourth box covers its end, on the page and in the clip.

## 12. Beyond SVG figures: design in progress (2026-10-08, not final, nothing built)

Decided so far:

- **Goal.** One link from the Mac produces clips for four kinds of content: (1) charts, graphs and time series; (2) tables, cards, call-outs and stat strips; (3) process, architecture and other diagrams; (4) the page's simulation. Siddarth has about 20 pages like this, some with several pages (for example The-Autonomous-HR).
- **Why this is needed.** The Autonomous-HR page has no SVG at all (run of 2026-10-08: "No SVG figures were found"). SLUDGE has 11 SVG figures, but they take their colours from the page's CSS classes, which the reader ignores, so boxes, text and arrows would come out wrong.
- **Never drop a figure silently.** SLUDGE has a small line chart (a `polyline`) that the reader dropped because it has fewer than 2 steps. Every figure found must be drawn or listed under Notes.
- **Planned order of work:** 3 (diagrams, with CSS classes, `path` arrows, circles, ellipses, polylines), then 1 (charts), then 2 (HTML elements), then 4 (simulation, needs its own design).
- **How HTML is read: redrawn in Manim, not screenshots.** Clips has no layout engine of its own, so a headless browser is used only as a measuring tool: it reports each element's position, size, colours, fonts and text, and Manim redraws from those numbers, assembling piece by piece as in section 4.
- **Where the browser runs: on the Surface, one job at a time** (not on the Mac, not Python-only). It never runs together with Manim or Gemma.

Open, to settle before building:

- ~~Memory, heat and time of the browser on the Surface are not measured.~~ **Measured 2026-10-08, see below.**
- How each kind of element is recognised, what each assembles like (a clip of each type must be watched in Resolve before its motion is settled), and the design of point 4.

Measured on 2026-10-08 (SLUDGE, `tools/measure_browser.py`, Surface idle, turbo off):

- **Installed:** Playwright 1.63.0 with Chromium Headless Shell 153 in `~/measure-env` (separate from `~/clips-env`, so Manim is untouched). About 114 MB download. Chromium started without `sudo` and without extra system libraries on Ubuntu 26.04.1.
- **Firefox removed** from the Surface (snap and its system package) so Chromium is the only browser. Its data snapshot is kept by Ubuntu for about 31 days. Playwright cannot drive a system Firefox anyway.
- **Load and read of the whole page: 13.1 s** (the wait for the network to go quiet dominates; the same page read locally took 3.4 s).
- **Browser peak memory: 511 MB** (all Chromium processes added up). Manim peaks near 660 MB. They never run together.
- **Temperature: 34 C at start, 37 C peak.**
- **What it read from SLUDGE:** 114 parts (11 SVG figures, 9 tables, 11 persona cards, 10 ADR cards, 7 user-story cards, 9 pipeline steps, 15 call-outs, 6 stat labels, headings), each with position, size, colours, fonts. For the SVG shapes it returns the colours that come from the page's CSS classes (for example a white box with a grey outline), which is exactly what the reader misses today.
- **Not yet checked:** that arrow heads and dashes come through from the CSS; that a page which draws itself with JavaScript (the `<canvas>` charts, the simulations) gives usable numbers; peak memory on a page much larger than SLUDGE.

Decided 2026-10-08 (context: the clips go into longer videos Siddarth edits in Resolve, for a portfolio, client pitches and a YouTube channel; they must be error free):

- **SUPERSEDED the same day by section 16.** ~~A clip looks exactly like the page.~~ The page stays the single source of truth. TOGAF, C4 or ArchiMate notation and any Google style apply to the pages Siddarth builds, not to the clips. Reason: a clip that differs from the published page would show two versions of one design, and choosing a symbol type for each box (ArchiMate) is a judgment the tool cannot make error free.
- Not decided and not needed now: a separate style layer on top of the exact redraw. Raised as an option; revisit only if Siddarth asks, and only once he names the style system (Material Design, or a link to the guide he means).

Decided 2026-10-08, to be confirmed on a real clip in Resolve before it counts as settled (section 3 rule):

- **A line chart (polyline) draws itself left to right in one stroke, then its labels and any dashed marker line fade in.** Soft start and end like arrows, about 2 s. Offered and not chosen: points appearing one by one with the line growing between them; the whole chart fading in at once.
- **Style of every shape comes from the browser's computed style** (fill, stroke, width, dashes, arrow head), not from the shape's own attributes. SLUDGE's arrows are all straight lines drawn as `path` shapes; curved paths stay free curves as today.
- **A timeline (a line with dots or rings on it) assembles: the line draws first (as an arrow, 0.9 s), then the dots appear left to right, each with its label,** using the same soft fade as box parts. A dashed ring (an illustrative point) appears in its place in the order. Offered and not chosen: dots first, then the line; everything at once. Also to be confirmed on a real clip.

## 13. Built 2026-10-08: diagrams read through the browser (item 3 of section 12)

- `clips/browser_read.py`: runs with `~/measure-env/bin/python`; opens the page in headless Chromium and writes the computed style of every shape in every drawing (colours, line width, dashes, arrow head, fonts, opacity of the shape and its groups).
- `clips/read_page.py`: lays that style over the shapes' attributes. Pairs shapes by position in the page; a drawing whose shape count differs (built by the page's own script) falls back to attributes only and says so under Notes. New step kinds: `dot` (circle, ellipse), `polyline`, `guide`. A straight two-point `path` is an arrow like a `line`. Dots sitting on a horizontal line are a timeline: left to right, each with its nearest label (within 40 figure units), straight after the line. A headless line after a polyline is a `guide`. Colours with see-through parts (rgba, fill-opacity) are honoured. A drawing that cannot be drawn is no longer dropped silently: every figure left out is listed under Notes with the reason.
- `clips/draw_figure.py`: draws dots, polylines (2.0 s, `LINE_CHART_S`) and guides (fade in together with the labels after them). Rectangles and dots share one fill-and-outline routine; rectangles draw as before. The approved motion constants are unchanged.
- `clips/run.py`: runs the browser step before reading. If the browser is missing or fails, the run goes on with the old reader and says so under Notes.

Checked 2026-10-08, off the Surface (a Linux machine with Manim 0.21.0 and Chromium 1194):
- SLUDGE read with the browser: 11 figures (was 10 with wrong colours); figure 1 drawn to its last frame matches the page (white and tinted boxes, grey outlines, dashed arrows with heads); the timeline and the line chart with its marker drawn and watched frame by frame at low resolution, motion as chosen.
- KnowledgeFlow (a page that styles shapes by attributes), reader with the browser against the old reader: 239 comparable steps, 0 differences.

Not checked: a full 1080p run on the Surface (time, memory, heat); the transparent and solid files of the new shapes; the live link (blocked here); pages whose drawings are built by script; figure titles (the reader takes the last line of text before a figure, which on SLUDGE is the italic sentence, not "Fig. 1.1 - System Context"; not changed, needs a decision).

## 14. Page sets (several linked pages in one project): design in progress (2026-10-08, not final, nothing built)

Decided so far:

- **Clips reads the published site, never the repo**, so which GitHub account holds the project does not matter.
- **Finding the pages: option 1.** From the landing page Clips follows links to pages in the same folder of the same site (a project like `/SLUDGE/` stays inside `/SLUDGE/`), at most 2 levels deep, never leaves the site. Before any drawing it shows the list of pages it found; Siddarth approves it and adds by hand any page nothing links to. Most projects have a single index page; a few (for example The-Autonomous-HR, 11 pages: `index.html`, `page-02` to `page-10`, `page-glossary`) have several, all linked.
- **Output is one folder per project**, named for the project (examples given: SLUDGE, AUTO-HR), not per page. Files inside are named by page and by kind and number of the item (examples given: page 1 Fig 1, Table 1).

- **Project name: from the link, as in section 2, no override** (`sludge`, `the-autonomous-hr`; chosen 2026-10-08 over an optional typed name and over the page title). Siddarth can rename a folder in Finder afterwards.

- **File names:** `page<NN>_<kind><NN>_<short-name>_solid.mp4` and `..._clear.mov`, for example `page01_fig01_system-context_solid.mp4`. The page number comes from the page's file name (`page-08.html` is page 8; `index.html` or a single page is page 1); the item number is the order on the page; the short name is made from the figure's own label, or from its heading when it has no label (chosen 2026-10-08 over order only and over the page's own label). Tables, cards and other kinds follow the same pattern when they are built.

Open: how a repeated menu or header is kept from being clipped on every page; what a page set run shows in `clips status`; pages that are plain images (the HR index embeds its architecture diagram as base64).

## 15. Built 2026-10-08: page sets (section 14 as designed)

- `clips/pages.py`: finds the pages of a project (landing page plus links in the same folder of the same site, 2 clicks deep, at most 30), numbers them (from the file name; the landing page is 1; a page without a number such as `page-glossary` takes the next free number after the highest), and makes clip names (`page07_fig01_agent-topology`).
- `bin/clips`: `clips <link>` asks the Surface for the page list. One page: starts at once. Several pages: prints the list and asks in Terminal `Start? (y, n, or paste a link to add a page)`; nothing is drawn before `y`. More than 30 pages: nothing is started. A link that cannot be read is reported and nothing is started.
- `clips/run.py`: `discover`, and `start` with the approved page list. All pages are downloaded and read first (so the full list of clips is known), then drawn page by page. A page that cannot be downloaded is skipped and listed under Notes. `clips status` shows `page 03 (3 of 11), <clip name> (n of total)`.
- `clips/render.py`: output names come from the figure's `file` name.
- Naming is the one chosen in section 14. **A run of an older page (for example VaultRAG) now makes `page01_fig01_...` names, and at the end of a successful run the old `figure-NN` files in that folder are removed as "no longer on the page" (the existing rule).**

Checked 2026-10-08 on the machine that built it (Linux, Manim 0.21.0, Chromium, zsh), with a local test site of three pages standing in for the web and a stand-in for `ssh` that runs the Surface side on the same machine: prompt (`x` refused, `y` accepted, `n` stops, a link is added without duplicating, no terminal stops), list of three pages, three clips drawn, copied, proven identical and deleted, correct file names, old files removed at the end, a missing link reported. 8 unit tests of `pages.py` (`python3 -m unittest tests.test_pages`).

Not checked: the real Surface and Mac (real `ssh`, macOS `shasum`, notifications); a real multi-page site such as The-Autonomous-HR (the web is not reachable from the build machine); the 30-page limit end to end (only in a unit test); heat, memory and time of a long run.

## 16. The house look (2026-10-08): overrides "a clip looks exactly like the page"

**Decided by Siddarth, 2026-10-08, after seeing the animated SLUDGE Fig 7.2 clip: every future clip looks like that video.** He offered no middle way (not a per-run option, not exact-like-page by default). The page's own colours and fonts no longer set the look. The page still supplies the content: its text, structure and order (sections 4, 12 and 13 stand).

The reference is `docs/look/sludge_fig72_scene.py` (a Manim scene, 1920x1080, 25 fps, 37.6 s) and its still design, the Design canvas artboards "SLUDGE Component Diagram" (https://claude.ai/artifact/GjQwMHNqkvZdCLhZgyHWqw, private to Siddarth). What defines the look:

- **Ground and colour:** near-black green `#0f1714`; off-white `#f1eee6` text; muted green-grey `#a8bcb0` for sub-labels; mint `#8fd1a3` outlines; cyan `#3bb8d9`; vermilion `#e0482b` (fill `#bc3419`); pink `#f3a3ba`; panel `#1b2b26`; soft line `#cfd8d1`.
- **Type:** Unbounded (bold, capitals) for names and titles; IBM Plex Mono for sub-labels, captions and the key. Both free (Google Fonts).
- **Shapes:** rounded cards (14 px corners at 1920 wide), thin lines, a dot at the start of every arrow, arrow heads, dashed fallback lines in vermilion, a pill callout joined by a ring-and-line link.
- **Title block:** a kicker line with a vermilion "/" (`/ <PROJECT> · FIG. x · C4 LEVEL 3`), the title in wide capitals with one word on a vermilion highlight block that wipes in, a mono subline, a mono source line bottom right.
- **Motion:** the approved standard of section 3 (title 1.3 s, parts 1.18 s with 35% lag, arrows 0.9 s, hold 3.0 s), plus: dots pop in with their arrow; a highlight block wipes in from the left; a **focus effect** at the end (a veil dims everything except the path being talked about, a callout wipes in, then the veil lifts), 0.8 s dim, 0.9 s callout, 2.4 s hold, 0.8 s lift.
- **Style source:** Siddarth's reference was the YouTube channel Search Party (dark ground, wide capitals plus mono, orange accent, circuit-line connectors, dimming of what is not in focus). The fonts used are free look-alikes, not the channel's typefaces. Only the presentation style is matched, never branding or logos.

**This look is not final.** Siddarth will change transitions and effects as he audits more clips. Treat everything under "Motion" above, and the look generally, as a first version. A change to it needs a real clip watched in Resolve before it counts as settled (CLAUDE.md).

**Decided 2026-10-08 (chosen over a per-project text file and over a model draft):** every word in a clip comes from the page. The kicker is the project name plus the figure's own label; the source line is the page and section name; the key lists only colour groups the page itself names; there is no callout, and no arrow label, unless the page contains that text. Nothing is invented.

**Decided 2026-10-08 (chosen over one colour for all boxes and over a role rule):** a box's colour comes from the page's own colour groups. Each distinct colour group on the page gets one palette colour, in order of first appearance, and keeps it on every page of the same project. The key lists a group only if the page names it; otherwise the colours stay consistent but unlabelled. The tool never decides what a box is.

**Decided 2026-10-08 (chosen over a flow trace on every figure and over no focus effect for now):** the focus effect runs only when the page itself marks something: a dashed line, or a box with a distinct highlight colour. It dims everything else and keeps the marked path and the boxes it joins. It shows an arrow label only if the page has one, and never a made-up callout. A figure with no cue gets no focus effect.

**Decided 2026-10-08 (title highlight):** the vermilion highlight block goes on the words the page itself emphasises in the figure's heading (bold, italic or coloured). If it emphasises nothing, the block goes on the last word of the title, as the page writes it (brackets kept). Not chosen: always the last word; no highlight.

**Not yet designed (needed before the drawer can produce this look from any page):**
- ~~What the focus effect dims and what it highlights when the page gives no cue.~~ Decided 2026-10-08, see below.
- How the look applies to elements that are not diagrams (tables, cards, stat strips, charts, the simulation).
- The transparent file (ProRes 4444) keeps the dark ground out; whether the solid file carries the ground and the transparent file only the drawing is not yet decided.

## 17. Built 2026-10-08: the house look in the drawer (section 16 as decided)

- `clips/look.py` (new): palette, the two fonts, colour groups. A shape's group is its outline colour, else its fill, if that colour is not neutral (saturation under 0.15 counts as neutral: white, grey, black, pale fills). Groups get palette slots (mint, vermilion, pink, cyan, lavender, amber) in order of first appearance across all pages of a project; `run.py` writes the map (`groups`) and `project` into every page's `page.json`. More than 6 groups: colours repeat, and a note says so. Neutral boxes get the panel style.
- `clips/draw_figure.py` (rewritten): the house look. Kicker `/ PROJECT · FIG. x`; title from the figure's label (the text after "Fig. x -"), or its heading if it has no label; highlight on the words the page emphasises in that heading (bold, italic, marked or coloured), else on the last word; the caption as a mono subline; `SOURCE · PROJECT · <section heading>` bottom right; cards with the name in capitals (Unbounded) and sub-lines in mono, a box with 3 or more texts left-aligned; dots at the start of arrows with heads; dashed lines vermilion; line charts, timelines and markers as in sections 12 and 13. Text that does not fit a box shrinks to 65%, then wraps to two lines, then is drawn at 65% and listed under Notes. The focus effect runs only when the figure has a dashed arrow or a dashed marker line (0.8 s dim, 2.4 s hold, 0.8 s lift; it fades the drawn pieces, so it also works in the transparent file); no callout. The approved motion constants are unchanged.
- `clips/read_page.py`: figures now carry `emphasis` (the emphasised words of the heading) and `section` (the `h2` it sits under).
- `clips/render.py`: the solid file's ground is the house ground (`#0f1714`); the transparent master has none. Drawer notes come back into the run's Notes.
- `clips/run.py`: fetches the two house fonts once (from the Google Fonts repository, with the Google Fonts style sheet as a fallback) and the page's own fonts are no longer fetched; computes the project-wide groups.
- No separate key is built: a figure's own legend (swatches and words) is drawn like any other part of the figure, in the house look.
- The focus cue "a box with a distinct highlight colour" (section 16) is not built: only dashed lines count. Revisit with real clips.

Checked 2026-10-08 on the build machine (Manim 0.21.0, ffmpeg, fonts installed): SLUDGE figures 1, 7 and 9 drawn, then figures 7 and 9 through the whole render stage (master, solid mp4 on the house ground, transparent mov with alpha 0 at the corners). 35 s clip for figure 7, render 42 s, peak memory 491 MB here. 14 unit tests (`python3 -m unittest tests.test_pages tests.test_look`).

Not checked: the real Surface (fonts download there, speed, heat); Autonomous-HR or any page other than SLUDGE; titles longer than the title block; pages with emphasised heading words; figures with many boxes (the text-fit rule on small boxes); watching the clips in Resolve.
Seen on SLUDGE figure 7: the page's Member App and Human Review Queue boxes overlap (a page flaw, now drawn as the page has them); and because colours go by order of first appearance across the whole project, the agents come out pink there, not mint as in the reference clip. SLUDGE has 8 colour groups, so two colours repeat.

## 18. Tidy layout (2026-10-08): design in progress, not final, nothing built

Why: the first clip drawn by the tool (SLUDGE Fig 7.2) followed the page's own geometry, which has slanted arrows and two overlapping boxes (Member App and Human Review Queue). The clip made by hand had right-angle arrows and no overlaps, and Siddarth wants that quality from the tool.

**Decided 2026-10-08 (chosen over right-angle arrows only, and over a full automatic re-layout):** the tool tidies the page's layout in two ways, and never invents words or connections.
1. **Right-angle arrows.** Each arrow leaves the edge of its box that faces the target and runs horizontal or vertical with at most two bends.
2. **Automatic overlap fixing.** Boxes that overlap are nudged apart by the smallest move that clears them; every move, and any overlap that could not be fixed, is listed under Notes.

## 19. Built 2026-10-08: tidy layout (section 18 as decided)

- `clips/layout.py` (new, pure Python): runs on every figure when it is read.
  - **Overlaps:** two boxes that have text and partly overlap are moved apart along the axis of least overlap by the overlap plus 16 units. **Deviation from the design text:** the move is split between the two boxes (half each) unless one of them contains other boxes, because the design's limit (a box moves at most 25% of its own size) would have refused the very case that started this (Fig 7.2: Human Review Queue alone would have moved 28% of its width; split, each moves about 16% and 14%). A move that creates a new overlap, or exceeds the limit, is not made and is listed under Notes. A box inside a bigger one is a container, not an overlap.
  - **Arrows** tied to the two boxes at their ends get right-angle routes. Two boxes side by side or one above the other: a straight arrow when enough of their facing sides overlap (a lone arrow keeps the place the page gave it; several arrows between the same pair spread evenly along the shared part), else a Z. Boxes diagonal to each other: the first of four routes that does not run through another box (an L out of the side into the top or bottom; an L out of the top or bottom into the side; a Z through the gap between the boxes' columns; a Z through the gap between their rows). Arrows that share a side of a box spread out along it in the order of where they come from; a straight arrow keeps its place and the others keep clear of it. Labels riding on an arrow move to the middle of its longest segment. The frame grows to hold what moved.
  - A route that still runs through a box, two boxes that touch, or an overlap that cannot be fixed within the limits are listed under Notes; the arrow or box stays as the page draws it.
- `clips/read_page.py`: calls the tidy step and returns its notes with the run's notes; labels moved onto an arrow are flagged `rider`.
- `clips/draw_figure.py`: a bent arrow draws its segments one after another within 0.9 s (soft start and end over the whole), the head on the last segment, the dot at the start.
- Words, connections, order of assembly and colours are untouched.

Checked 2026-10-08 on the build machine: 14 unit tests of `layout.py` (28 tests in all); SLUDGE figures 1, 2, 4 and 7 drawn: Fig 7.2 now has the same right-angle layout as the clip made by hand, with the two overlapping boxes moved 28 units apart each; Fig 1.1 has right-angle arrows with separate entry points and no arrow through a box; figure 7 went through the whole render stage (35 s render here). On the KnowledgeFlow page, a denser page, the tool reports 2 arrows that run through another box, 1 overlap it cannot fix and 1 arrow between touching boxes, and draws them as the page has them.

Not checked: the real Surface; any page other than SLUDGE and KnowledgeFlow; routes where a box is much taller than its neighbours; labels that sit near but not on an arrow; a figure with many arrows into one box.

## 20. HTML parts of a page (tables, cards, diagrams built from HTML): card grids, tables, recognition and approval decided and built (section 21); the rest still in design

Why: the Autonomous-HR run (2026-10-08) found no figures on 11 pages. Pages 04, 07 and 09, read in full, have no SVG, canvas or picture: every diagram, card grid, table and code block is HTML and CSS.
- Page 04: a simulation (scenario pills, a phone chat, 8 pipeline nodes that turn active and done, a reasoning stream, an owner-approval card) and 8 step cards.
- Page 07: 6 agent cards, a state machine (7 state rows, 10 transition rows), a sequence diagram (8 actors, about 44 absolutely positioned pieces), 7 tool rows, 4 HITL cards, 6 guardrail cards.
- Page 09: an architecture diagram (2 dashed regions, 18 service boxes, 12 arrows written as the text characters + and an arrow glyph), 12 service cards, 6 Terraform code blocks, 6 control cards, 7 pipeline steps, 1 table.
- No chart on these three pages. Class names differ by page and project (`arch-svc`, `agent-card` here; `dbox` in SLUDGE).

**Decided 2026-10-08 (chosen over generic rules only, a per-project file, and markers only): generic rules plus an optional marker.**
- Clips guesses with structural rules: repeated sibling boxes are a card grid; a `<table>` is a table; `<pre>` or code boxes are code blocks; a bordered group of boxes joined by arrow characters or positioned lines is a diagram.
- Siddarth can force or fix any guess by putting `data-clip="diagram"`, `"cards"`, `"table"` or `"skip"` on an element in his page.
- Clips lists what it recognised before it draws.

**Decided 2026-10-08 (chosen over a y/n question and over no approval): a text file, then `clips approve`.** After reading every page, Clips opens a text file on the Mac with one line per recognised part (for example `page07 · agent cards · 6 cards`). Siddarth deletes the lines he does not want, or changes a kind, then runs `clips approve`; nothing is drawn before that.

**Decided 2026-10-08 (cards, chosen over everything shrunk to fit, and over top two levels plus the first sentence): a card shows its top two text levels, ranked by the page's own type size and weight.** For the Leave Agent card that is the badge, the name and the first sub-line. Lower levels are not drawn, and the approval file says how many were left out (`+ 4 more lines hidden`). A `data-clip-text="all"` marker on a card shows everything.

**Decided 2026-10-08 (grids, chosen over one card at a time and over the whole grid at once; motion to be confirmed on a real clip): a grid of cards assembles row by row.** The grid keeps the page's own layout, scaled to the frame. Cards in a row appear one after another about 0.15 s apart, each with the approved part motion (outline, then name, then sub-line); the next row starts when the row above has settled.

**Decided 2026-10-08 (tables, chosen over cell by cell, column by column and all at once; motion to be confirmed on a real clip): a table assembles header first, then row by row.** The outline and the header row appear first, each header cell about 0.1 s after the last; then each row appears with its cells together, a small stagger between rows, from the top down.

**Decided 2026-10-08 (big tables, chosen over a scrolling camera and over shrinking however small): split by rows into parts.** Text shrinks to fit down to 14 px at 1080p. If the table still does not fit, it is split into parts, each with the header row repeated, named `<name>_part1`, `_part2`, and so on; each part is its own clip. Columns are never split. A note says how many parts were made. Only the page's own words are used; nothing is shortened.

Open: what each kind looks like in the house look and how it assembles (each needs a clip watched in Resolve); the simulation; code blocks; state or transition lists; how sizes, wrapping and long text are handled when an HTML box is redrawn.

## 21. Built 2026-10-08: recognition, approval, card grids and tables (section 20 as decided)

What is built (code: `clips/html_parts.js`, `htmlparts.py`, `approval.py`, the two new branches in `draw_figure.py`, `clips approve` in `bin/clips`):
- **Recognition.** The browser step finds card grids (sibling boxes with the same tag and first class, at least 120 x 56 px, at least 2 text blocks, never in nav, footer, button or svg) and `<table>` elements with at least 2 rows. Markers `data-clip="skip"` and `data-clip-text="all"` work; the other markers of section 20 (`diagram`, `cards`, `table` forced on an element) are not built yet. A group with 2 or more arrow glyphs is a diagram: it is only listed, not drawn.
- **Approval.** After every page is read the run writes `parts.txt` (one line per card grid or table: `name | kind | summary | title`; diagrams are listed in `#` comment lines) and waits with no time limit (state "waiting for approval"). The Mac collector opens it with `open -t` and shows a notification. Siddarth deletes the lines he does not want and types `clips approve`. A name that is not in the list is ignored with a note. **Changing a kind in the file is not built**; delete the line instead. SVG figures are not part of this list and are always drawn.
- **Cards.** A card shows its leading short text blocks (each at most 70 characters), up to 3 (the largest is the name, in capitals; the others are small mono lines, in the page's order). A long paragraph ends the list; the summary says how many lines were left out (`+ 24 more lines hidden`). The first version of section 20 said "top two levels"; 3 leading lines was chosen in the build because the page's badge, name and sub-line are three lines. Grid: the page's own number of columns; if the grid is too tall for the frame it gets more columns (up to 4), with a note. Card height grows up to 150 px in a short grid. A card's colour group comes from its 2 px or wider top or left border, else its background. Cards appear in reading order, row by row, 0.15 s apart, each fading in 0.8 s.
- **Tables.** Outline first, then header cells 0.1 s apart (with a rule), then the rows 0.3 s apart, each with its rule. Text 18 px, shrinking to 14 px; if it still does not fit, the table is split by rows into parts, each repeating the header (`..._part2`). Column widths follow the page's proportions, never narrower than the longest word.
- **Title block.** For these parts the page's heading is the title (with its emphasised words in the red block), the section label is the kicker, the lead paragraph is the subline.
- **File names.** `page07_cards02_<label or heading>` and `page09_table01_<label or heading>[_partN]`.
- **Colour.** A near-black colour (brightness under 25%) is now a neutral, because a dark tint on a dark page is not a colour group. This also applies to SVG figures.

Checked 2026-10-08, in a scratch environment (not the Surface): the three real Autonomous-HR pages (04: 1 grid of 8 cards; 07: 6 grids of 4 to 10 cards; 09: 4 grids, 1 table of 9 rows x 7 columns, 1 diagram listed), a still frame of each kind, and a full clip of one grid and one table played frame by frame. 46 unit tests pass.

**Not tested:** the run on the real Surface and the approval round trip across the Mac and the Surface (`parts.txt` opening, `clips approve`); the transparent ProRes master and the solid file of these kinds; motion in Resolve (unconfirmed, see section 20); pages with many tables or a table with merged cells (`colspan` is read as one cell); card grids built with CSS grid or flex wrap that the page reorders visually.

**Still open:** the architecture diagram built from HTML (listed only), sequence diagrams, state machines, code blocks (a Terraform block comes out as a card with its title and file name), the simulation, non-SVG charts, pictures, the kind-change line in `parts.txt`.


## 22. Redoing clips and keeping code (2026-10-08): decided, nothing built

Why: the Autonomous-HR run made 78 clips. Siddarth will want to change several clips of a project at once, or one, without redrawing the rest. Today the only way is a full re-run (about 35 minutes), and a re-run that approves fewer parts would make the Mac collector delete the clips that are not in the run (a gap in section 21, found 2026-10-08).

**Decided 2026-10-08 (chosen over `clips redo <clip>` alone, over keep-one-line on a full re-run, and over per-clip settings now): a redo file per project, for bulk or single redraws.**
- The file is `~/Movies/Clips/<project>/redo.txt`: one clip name per line, `#` lines ignored, only the name before the first `|` counts (same rule as `parts.txt`).
- `clips redo <project>` redraws every clip named in the file. `clips redo <project> <clip>` redraws one clip.
- A partial run draws from the page files the Surface already holds (`~/clips-work/<project>/pageNN.json`), so it does not download or read the pages again. A change in the page's own content needs a full run.
- A partial run never deletes any clip on the Mac. Clips that are no longer on the page are removed only after a full run (the delete bug is fixed in the same build).
- Per-clip instructions on a line (hide a card, show all lines of a card, and the like) are not part of the first version. They come later, when the clips have been watched and the needed edits are known.

**Decided 2026-10-08 (chosen over a scene file per clip): no Manim file per clip.** The one drawer `clips/draw_figure.py` draws every clip from the page data, so there is no per-clip code to edit by hand, go stale, or clash with a later change of look. Git holds the latest drawer; its history stays (old versions are not rewritten out of git). The Surface's copy of the code is made to hold only the latest files (the rsync line gets `--delete`).

**Already so, kept:** clips are never put on git; the Surface deletes a clip only after the Mac's copy is proven identical by checksum (section 5).

## 23. Built 2026-10-08: redo (section 22 as decided)

- `clips redo <project>`: if `~/Movies/Clips/<project>/redo.txt` does not exist, the Mac asks the Surface for the clips of the project, writes the file with every clip as a `#` line (name | kind | summary), opens it and stops. Remove the `#` from the clips to redraw, save, run the same command again. The file is sent to the Surface and a partial run starts. The file is kept, so a line left uncommented is redrawn again the next time.
- `clips redo <project> <clip>`: one clip, the file is not used.
- A partial run (`mode: partial` in the run's status) reads the saved `pageNN.json` files, draws only the named clips, and never deletes anything on the Mac. The "no longer on the page" clean-up of the collector now happens only after a whole run. Clips that were not approved in the first run have no plan on the Surface and cannot be redone; a whole run is needed.
- Refused with a plain message: no earlier run on the Surface, no uncommented line, none of the named clips exist, another run active. Names that do not exist are skipped with a note.
- The code on the Surface is kept as the latest files only: the rsync line is now `rsync -a --delete --exclude .git ~/repos/Clips/ surface:repos/Clips/` (CLAUDE.md).
- Tested in a scratch copy where the Mac script and the Surface code ran on one machine (stand-in `ssh` and `rsync`): the template, an empty file, a refused run. **Not tested:** over the real SSH to the Surface; a redo while the Mac is asleep; redo of a clip whose page was edited (it uses the saved plan, not the edited page).


## 24. Collector copies can no longer hang (2026-10-08)

Found on the Autonomous-HR run: after the Mac slept (12:35 to 20:36) the collector recovered, then one copy (`page09_cards01`, 81 MB of a clear file) made no progress from 21:30 to past 22:24 while the Surface waited. The copy had no timeout, so a link that died silently could hold the whole run for hours. Cause of the first gap: the Mac sleeping or the connection dropping (`Connection reset by peer`); the Surface waited, as designed.
- Every ssh the `clips` command runs now has a keep-alive (a dead link ends in about a minute) and every copy has `--timeout=120` (no progress for 2 minutes fails and is tried again, as a failed copy always was).
- Checked in a scratch copy (stand-in `ssh` and `rsync`): the list, redo and collect steps still work. **Not tested:** a real dead link on the Mac and Surface.
- Not changed: the Mac sleeping still pauses a run. Keeping it awake while a run is active (for example `caffeinate`) is not decided.

## 25. Keep the Mac awake during a run; scope narrowed to SLUDGE (2026-10-08)

**Decided 2026-10-08: the Mac stays awake while a run is active.** The collector starts `caffeinate -i -s -w <its own process>`: no idle sleep (and no sleep on mains power), and it ends by itself when the collector ends, which is when the run has ended. Built the same day. Limits, stated plainly: closing the lid still sleeps a MacBook (unless it is on power with an external display); the Mac also stays awake while a run waits for `clips approve`. **Not tested:** it cannot run on the build machine (macOS only); it was checked only by a syntax check.

**Decided 2026-10-08: abandon everything specific to Autonomous-HR; finalise the design decisions on a smaller project, SLUDGE.** The Autonomous-HR run (78 parts) is not used for further design. What stays: the generic code that came from it (recognition, `parts.txt` approval, card grids, tables, `clips redo`, the copy timeouts). What is dropped from the open list, because only the HR pages need it: sequence diagrams, state machines, the HTML architecture diagram (page 09), Terraform code blocks, and the page-04 simulation. Open for SLUDGE, to be designed one at a time (nothing decided yet): the 11th SVG figure the reader misses, the simulation (section 8 of the SLUDGE page), non-SVG charts, and checking the house look and the tidy layout on the real Surface with SLUDGE Fig 7.2.

## 26. Slow copy between the Surface and the Mac (2026-10-08): audit first, ProRes stays on the Surface

Found on the SLUDGE run of 2026-10-08, 22:40: the first clip (150 MB transparent file) waited on the Surface for the Mac's copy for more than 20 minutes. A timed test with nothing else of mine running except the collector's own copy: 30 MB from the Surface to the Mac took 5 min 41 s (about 0.09 MB/s). The Autonomous-HR run of the same day delivered about one 80 MB clip per 6 minutes (about 0.2 MB/s). Siddarth reports that earlier runs the same day (and the day before) delivered all their files in under 30 minutes, so the link has probably degraded; the old clips may also have been smaller. Neither is measured yet.

**Decided 2026-10-08 (against sending Manim's lossless master and making the ProRes on the Mac): the Surface keeps making every file; one machine does the work of a clip, the Mac only receives it.** "I do not want to engage 2 hardware resources for the same task." Measured for the record, not adopted: Manim's lossless transparent master of a 7.8 s clip is 8.4 MB, the ProRes 4444 file made from it is 34.4 MB (qscale 24: 25.4 MB), so a Mac-side conversion would copy about 4 times less.

**Decided 2026-10-08: the run is stopped, the link is audited, the cause is fixed, then SLUDGE is run again.** Order: (1) stop the run and the collector, (2) measure the link with nothing else using it, (3) fix what the measurement points to, (4) run SLUDGE again. Nothing about the clips changes until then.

**Cause found 2026-10-08 (audit, 23:40 to 00:10):** the Surface had been moved to a spot further from the router, tucked away. Measured with the same command (20 pings from the Surface to the router, `192.168.0.1`): tucked away, average 713 ms, worst 2671 ms, 3 packets queued; back on the open shelf, average 14.1 ms, worst 99 ms, which matches the Mac's own 13.8 ms. The Mac side was never the problem (Mac to router 13.8 ms, no VPN: the route to the Surface is on `en0`, no VPN service is listed). Not explained: the Wi-Fi signal reading barely changed (54 tucked away, 56 on the shelf) while the delay fell 50 times, so the signal percentage alone does not show this fault; the ping to the router does. Ruled out: a second interface on the Surface (it has only `wlp2s0`), a VPN on the Mac. Not done: the power-saving change (not needed unless the delay comes back). The 30 MB speed test on the quiet link is still to be repeated.
**Rule for the future:** keep the Surface open on the shelf, lid open, in the place it was, and before a long run check the link with `ssh -n surface "ping -c 20 192.168.0.1 | tail -2"`: an average above about 50 ms means the copies will crawl.

**Final cause and cure, 2026-10-09 (the placement was not the whole story):** after the move back the pings to the router were healthy (14 ms), but bulk transfers were still 30 to 50 times too slow, and 1400-byte pings showed 5 duplicates per packet. The Surface's Wi-Fi chip (driver `mwifiex_pcie`, Marvell) had fallen to 11 Mbit/s send and 13 Mbit/s receive at -56 dBm. Changing the connection's power-saving setting needs `sudo` (`nmcli connection modify` was refused). **A reboot of the Surface cured it:** 78 Mbit/s send and 104 Mbit/s receive at -54 dBm, and 5 MB from the Surface to the Mac took 2.6 s (it took 57 s before), about 22 times faster. Lesson: a healthy ping to the router does not prove a healthy link; the check is a 5 MB transfer (`time (ssh -n surface 'head -c 5000000 /dev/zero' | wc -c)`, a few seconds is healthy, 30 s or more is not) and, if it fails, a reboot of the Surface (`ssh -t surface 'sudo reboot'`). It may come back; if it does, the next step is turning Wi-Fi power saving off with `sudo`, which needs Siddarth's go-ahead. Not found: why the chip degraded; it had been up for an unknown time.

## 27. Built 2026-10-09: `clips kill` (decided by Siddarth: "like approve and redo, there must be a command to stop the run")

- `clips kill` asks "Stop the run of <name>? Clips already drawn are kept. (y/n)" in the Terminal; `clips kill -y` skips the question; without a Terminal and without `-y` it refuses.
- On the Surface the run and everything it started (Manim, ffmpeg: one process group) get SIGTERM, then SIGKILL after 5 s if still alive. The status becomes `stopped` with the result "Stopped by clips kill. N of M clips had been drawn." The working folder `work` is removed. Clips already in `ready` are kept, and the Mac collector still copies them, then ends by itself.
- Nothing on the Mac is deleted, and the "no longer on the page" clean-up does not run (it only runs after a whole run that finished). The Mac collector is not stopped; a new run uses it.
- If no run is active it says so and does nothing. Why it exists: a mistaken start needed `pkill` typed by hand over SSH, and the first version of that command matched itself.
- Tested in a scratch copy (stand-in `ssh`): no run (says so), a run mid-draw (run and its Manim processes gone, status `stopped`, `work` folder removed), no Terminal. **Not tested:** on the real Surface; stopping a run while it waits for `clips approve` (same code path); a run that ignores SIGTERM (SIGKILL follows, not exercised).

## 28. Built 2026-10-09: "hide" words on a redo line (decided by Siddarth: option 1, words after the clip name in redo.txt)

Why: the first edit he wanted on a clip (`page01_fig01_system-context`) was to remove three pieces of text: `/ SLUDGE · FIG. 1.1` (kicker, top left), `C4 Level 1. Deliberately no SLUDGE component yet ...` (subline under the headline) and `SOURCE · SLUDGE · C1 CLIENT BRIEF` (source line, bottom right). Section 22 had left per-clip instructions for later.
- **Syntax:** a line of `redo.txt` is `<clip name> | hide kicker, subline, source`. Any of the three words, in any order, commas or spaces. Other `|` fields on the line (kind, summary) are ignored, so a line of the generated template works after removing the `#`. An unknown word (for example a typo) refuses the whole redo with a plain message and starts nothing.
- **Where it applies:** the file is now sent to the Surface for a single-clip redo too, so `clips redo <project> <clip>` uses the clip's line if it has one. A redo with no line for a clip redraws it as it was.
- **Effect:** the named parts are not drawn and not animated. The headline, the diagram and everything else keep exactly their places (the layout is not rearranged), and the clip keeps its length. The `_clear.mov` and `_solid.mp4` are both made again. The run's Notes list what was left out (`... drawn without kicker, source, subline (redo.txt)`); hiding a subline that a clip does not have is also noted.
- **Applies to that redraw only.** It is not remembered: a later full run, or a redo of the same clip without the line, draws the parts again. Making it permanent is not decided.
- Not built: hiding the headline or anything inside the diagram, cards or tables.

Checked 2026-10-09 in a scratch copy where the Mac script and the Surface code ran on one machine: the last frame of SLUDGE Fig 1.1 with and without the three words (only those three texts differ, nothing moves); the whole path with a single-clip redo and a line in the file (the delivered `_solid.mp4` has an empty background where the kicker, the subline and the source were, and the headline is still there); a typo word refused; 49 unit tests pass. **Not tested:** on the real Surface and Mac; the transparent `_clear.mov` was made but not looked at; the motion of a clip without a kicker, watched in Resolve (the title now fades in without the kicker, same 1.3 s).

## 29. Built 2026-10-09: more edits on a redo line, and labels no longer covered by bars

Why: Siddarth's second test of redo, on three SLUDGE clips: `page01_fig02_stakeholder-persona`, `page01_fig10_running-cost-vs-cost`, `page01_table01_01-client-brief`. His wishes: hide kicker, subline, source; the orange block on "Relationship Map" and on "Cost of Inaction" (the default marks only the last word); the drawing bigger now that the title text is gone; some labels one size bigger; the bar in Fig 12.1 covering the label "Cost of inaction avoided"; the table 20% bigger with the cell text 2 points bigger.

**Decided 2026-10-09, his answers "1a, 2a, 3a":**
- **1a, enlarging a drawing:** the side margins go from 96 px to 48 px (word `fill`), about 5.6% bigger. Found: these drawings are wide and short, so they are limited by width, not height; freeing the title text cannot make them bigger, only the margins can. The title keeps its own width and place.
- **2a, sizes are literal pixels** on the 1920 x 1080 picture (`size +1 "text"`, `text +2`). The labels are about 20 px, so +1 is +5%; more can be asked after seeing it.
- **3a, a label covered by a bar** goes onto two lines in the free space beside the bar (the bar is data, it is not moved). This is a fix for every clip, not an edit: it is drawn this way in every run now, and a Note says so. If even two lines do not fit, the label is drawn smaller (not under 65%) and a Note says so.

**Syntax (grammar in `clips/edits.py`; every field after the clip name, separated by `|`):**
`hide kicker, subline, source` / `highlight "Relationship Map"` (the phrase must be in the headline, words in a row; every place it occurs) / `fill` (drawings; tables get the same wider room) / `size +1 "Governance", "Risk & Cost"` (drawings; the whole text, any case; may be given more than once; -5 to +10) / `scale 120%` (tables: width and height both; 50% to 300%) / `text +2` (tables: all cell text including the header). Curly quotes from a text editor work. A mistake in any word refuses the whole redo with a plain message naming the line. Words that do not apply to the clip (fill on a card grid, size on a table, scale on a drawing) change nothing and a Note says so; a text named in `size` that is not in the clip, or a phrase not in the headline, is noted too.
- **Tables:** laid out again from the words of the cells at the new size, as wide and as high as asked (the extra height becomes padding above and below the text), but never beyond the frame: if it does not fit, the scale comes down 5% at a time, then the text size 1 px at a time, and a Note says what was done. Words in cells are never lost (tested).

Checked 2026-10-09 in a scratch environment with the real fonts: Fig 2.1 and Fig 12.1 of SLUDGE (the three texts gone, the right words in the orange block, the drawing wider by the margin change, the label sizes, the label on two lines with the bar free); a table at exactly 120% in both directions and +2 px; the Autonomous-HR table (already filling the frame) falling back to 100% with a Note; the whole path with stand-ins for ssh and rsync, three clips in one redo; 54 unit tests pass. **Not tested:** on the real Surface and Mac; the real SLUDGE client-brief table (not available here, so whether 120% fits it is unknown); the `_clear.mov` files were made but not looked at; none of it watched in Resolve.

## 30. Confirmed 2026-10-09 on the real machines

Siddarth reviewed in Resolve the clips of the full SLUDGE run (34 clips, house look, tidy layout, card grids, tables) and the three redone clips of section 29 (`page01_fig02_stakeholder-persona`, `page01_fig10_running-cost-vs-cost`, `page01_table01_01-client-brief`, made by one `clips redo sludge` with edits on three lines, 3 clips in about 2 minutes). His words: "Reviewed all clips, happy with the result." This confirms: the edits of sections 28 and 29 as built, the two-line label for a label covered by a bar, `clips redo`, `clips kill`, the approval list, and the timing of the full run after the Wi-Fi cure of section 26. Not confirmed by this: the motion of the new card and table clips beyond his review, `clips kill` on the real Surface (not used yet), and the Mac staying awake (not observed).

## 31. Built 2026-10-09: one odd character no longer costs a clip; the 11th SLUDGE figure is closed

**The bug (found in the Autonomous-HR run, `page05_cards02_02-the-decision-maker`, error "rendered fewer glyph(s) than its non-space characters ... ligatures"):** Manim stops the whole clip when a text has a character it cannot draw. Reproduced here: an emoji (for example 😀) fails; an accented letter written as a letter plus a combining accent also fails; accented letters, ticks, arrows and currency signs in IBM Plex Mono draw fine. The text from that HR card was not available, so which character it was is not known; the cause class is known.
**The fix (every text the drawer makes, `make_text` in `clips/draw_figure.py`):** the text is first put in the composed form (a letter and its accent become one letter: the same text); if Manim still cannot draw it, the characters it cannot draw are left out and a Note says which characters and from which text. Not a retry: Python repairs or flags (rule of the factory repo). A word is never changed, only a character that no font here can draw is left out, and it is reported. Checked: a card grid with an accent, a decomposed accent, an emoji, ticks, arrows and £ € ₹ (the old drawer fails on it, the new one draws it, only the emoji is left out, with a Note). **Not tested:** the actual HR text; on the real Surface (its fonts decide which characters work).

**The 11th SLUDGE figure (first request of this series, "it has 11 SVG diagrams and the reader finds 10"):** closed. The SLUDGE page has 11 `<svg>` drawings and the run plan has figures 01 to 11 (the 11th is the phase timeline, `page01_fig11_phase-timeline`); the full run of 2026-10-09 drew all 11 with no "left out" Note. It was fixed on 2026-10-08 (section 14, the browser reads the page's CSS and the line chart is no longer dropped).

## 32. Built 2026-10-09: the edits are defaults for every clip (decided by Siddarth: "all the edit comments I gave are now global, for all clips generated here on")

His answers: **1b** hide the subline everywhere (cards and tables too, not only drawings), **2a** the orange block stays on the last word by default (a redo line's `highlight "..."` for more), **3b** no way to bring a hidden part back (no `show` word).
- **`defaults.txt`** (repo root, committed, sent to the Surface by the usual `rsync`): the line `* | hide kicker, subline, source | fill | size +1 labels | scale 120% | text +2`. Read by `clips/edits.py` (`load_defaults`), applied in `clips/render.py` to every clip of every run and every redo. A clip's own line in `redo.txt` is added on top: `hide` and `size` add up, other values of the clip win (for example `scale 130%` replaces 120%).
- **What each does:** the three small texts of the title block are never drawn; drawings get 48 px side margins (about 5.6% bigger) and every small label 1 px bigger (`size +1 labels`, new: it means the loose labels of a drawing, not the texts inside boxes); tables become 120% in both directions with cell text +2 px, as far as the frame allows (a Note says when one could not grow); card grids get only the hidden title texts. Fits and overlaps are handled as before (a label covered by a bar goes onto two lines).
- **Not default, as decided:** `highlight` (specific to a title), and nothing brings a hidden part back. A Note about an edit that does not apply (fill on a card grid, no subline to hide) appears only when the clip's own line asked for it, never for a default.
- **Not redrawn:** the clips already on the Mac keep their old look until they are drawn again (a full run, about 30 minutes for SLUDGE, or `clips redo`).
- Changing a default means changing `defaults.txt` and recording it here.

Checked 2026-10-09 in a scratch environment with the real fonts: a drawing (SLUDGE Fig 7.2 and Fig 5.1), a card grid and a table drawn with the defaults only: no kicker, subline or source, no Notes; a redo of two clips with no edits on their lines (the delivered file has nothing in the kicker, subline and source places and the headline is there); 57 unit tests pass. **Not tested:** on the real Surface and Mac; the look of `size +1 labels` on every kind of label of every SLUDGE figure (only Figs 2.1, 5.1, 7.2 and 12.1 seen); tables of other projects at 120%.

## 33. The simulation (2026-10-09): designed with Siddarth and built; motion to be confirmed on a real clip

**What it is on the SLUDGE page (section 8, read here in a browser):** a box with 4 persona buttons (Eve Moneypenny, Percy Vere, Penny Wise, Dr. Grace Underwood), a one-line description of the chosen persona, a tracker of 6 stages (Ingest/Paisawala, Detection/Vetter, Manager/grounding check, Escalation/Escalade, HITL/human decision, Governance/7 lenses, parallel) each with a bar and a time, and an output block of 12 or 13 lines per scenario (comments, `driver:`, `confidence:`, `evidence:`, `action:`, warnings). Everything is fixed in the page's own script (a global array `scenarios` of `{desc, timings, output}`); a play takes about 3 s. In the 4th scenario the grounding check fails and the page marks the stages from the 4th on as blocked.

**Decided 2026-10-09, his answers "1b, 2a, 3a":**
- **1b: one long clip with all four scenarios in a row** (about 70 s; chosen over one clip per scenario, which I recommended, and over an overview plus four). The name is `page01_sim01_08-simulation`. It is one line in `parts.txt`.
- **2a: slowed so it can be read.** About 1.2 s per stage (the dot turns amber, the bar fills in 0.9 s, the dot turns green, or red when blocked, and the page's own time appears), 0.3 s plus 0.1 s per output line. The times shown are the page's own numbers (a 0 counts as 300 ms, the page's rule; 1000 ms and more shown in seconds). Only the animation is slower.
- **3a: the persona callout:** the four buttons stay on screen; the chosen one lights up (mint edge, light text) and pulses once, the others dim.
- The order of one scenario: the chosen persona lights, its description, the six stages one after another, the output lines one after another, a 1.5 s hold, then everything clears for the next scenario (0.8 s). The first scenario starts after the whole panel fades in. The usual 3 s hold ends the clip.

**How it is built:** the browser step (`html_parts.js`) reads the `.sim-box`, its buttons and stages from the page and the global `scenarios` from the page's script; nothing is invented. `htmlparts.build_simulation` turns it into a figure (`kind` "simulation"); the drawer draws it in the house look: output colours comment grey-green, key cyan, value light, warning amber (the page's own classes `comment`, `key`, `val`, `warn`), the block dark, the stage colours mint (done), amber (running), vermilion (blocked). The title is the page's heading ("Simulation") in the orange block; the kicker, subline and source are hidden by the defaults like every clip. The `.sim-box` is no longer read as a card grid.
- **Pattern limit:** this works for pages built like SLUDGE's (`.sim-box`, `.scenario-btn`, `.sim-stage`, a global `scenarios`). A simulation that does not match is listed in `parts.txt` as "its scenarios could not be read from the page; it will not be drawn" (the Autonomous-HR simulation is built differently and is not drawn; dropped with the narrowing in section 25).
- **Blocked rule:** the page's own test, a comment line containing `failed-grounding` (lower case), blocks stages from the 4th on. Another page with another rule would not be blocked.

Checked 2026-10-09 in a scratch environment with the real fonts: the SLUDGE page read in a browser (4 scenarios, 6 stages, 12 to 13 lines); the last frame of the clip (scenario 4, red blocked stages, all 12 lines inside the block); 60 unit tests pass. **Not tested:** watching the motion (a full clip was made for Siddarth to watch in Resolve, see the next section); on the real Surface and Mac; a page with a long persona list that wraps onto two rows of buttons; text longer than the block (it is drawn smaller with a Note).

## 34. The simulation clip approved as presented (2026-10-09)

Siddarth watched the 70 s simulation clip of section 33 (all four SLUDGE scenarios, drawn in a scratch environment, not on the Surface) and said: "i like the video as youve presented it here. make the design to match that exactly." So the look and the motion of section 33 are approved as drawn, with nothing changed. To keep them exact, the timings are now named constants (`SIM` at the top of `clips/draw_figure.py`, listed in section 33 and with the other approved motion values: do not change them without a new approval on a real clip): intro 1.0 s, persona lights 0.5 s, pulse 2 x 0.2 s (scale 1.07), description 0.6 s, per stage dot 0.1 s + bar 0.9 s + finish 0.2 s, each output line 0.3 s + 0.1 s, hold 1.5 s, clear 0.8 s, then the usual 3 s end hold. Checked: the last frame of the clip is pixel-identical before and after the change to constants. The motion confirmed is that of the clip seen here; **not yet seen:** the same clip made by the Surface and delivered to the Mac.

## 35. Learning from Content-Factory and DataDomine (2026-10-10, read-only, ideas only)

**Why:** Siddarth asked (twice, the second time explicitly) for Claude to read the repos `siddarthrao-EA/Content-Factory` and `siddarthrao-EA/DataDomine`, because he has just settled, for the Content Factory, the same questions Clips now faces: how cards, sections, quotes, icons, tables, charts and graphs are styled, and how content maps to clips. The scope rule in `CLAUDE.md` was checked first ("is the plan in docs/state.md still the plan?": yes). Clips stays its own tool: silent clips only, the house look of section 16, Manim only; nothing from those repos runs inside Clips.

**What was read (the Content Factory side, Rev 7, 2026-10-10):** the visual-system decision record and build plan, the visuals stage (`families.py`, `data_families.py`, `components.py`, `kit.py`), the Phosphor icon set with its concept table, and the DataDomine theme. Found there and worth adopting:
1. **A closed list of visual families.** Every beat belongs to exactly one of ten families (Statement, Number, Event and timeline, Comparison, Chart, Process, Structure, Ranking, Evidence, Slot). A family always has a valid minimal form; when a check fails Python drops the item to Statement (or Slot), never a placeholder; "template needed" no longer exists. Their measured waste: placeholders took 9% and 14% of narrated screen time in two episodes, because a stage promised kinds that no template could draw. This is the same waste as the Lumen "Problem Statement" clip of 2026-10-10 (a strip of cross-reference cards, titled with the previous section's heading, while the problem statement itself was a paragraph with no clip type).
2. **Icons:** Phosphor only (MIT, 1,512 icons, regular and fill weights, drawn as filled paths that Manim renders reliably); a concept table maps about 44 concepts to icons (person, team, law, regulator, shield, lock, data, chart, ...); a concept with no icon gets a plain labelled box, never an icon from another set; regular weight for inactive, fill for active.
3. **Shared components with fixed specs:** node (icon, label, tag line, states inactive, active, dim), chip, badge, stat block (big number over a caps label with a baseline and period), quote card (verbatim only), text stack, pictogram row, timeline bar, chart parts (direct labels, dashed event marker, period bracket, latest value in the highlight colour).
4. **Motion pace, measured from references:** entrances about 0.3 s, fades about 0.6 s, draws and washes 1.5 to 3 s, nothing faster than 0.2 s; constant speed for data (draw-on), ease-out for entrances.
5. **Rules worth testing in Clips:** a chart of fewer than two real numbers is never drawn; one unit per chart; text never below 28 px at 1080p and at most three sizes in a frame (Clips today draws sub-lines at 14 to 20 px, smaller than that minimum: an open question for the standards).
**Not adopted:** the light paper base and Rosso Corsa red (Clips keeps its dark house look), footage and image slots, the model planner.

**Direction (Siddarth, 2026-10-10):** standardise the clips by content type, in the house look, one type at a time, starting with the project intro clip and the User Profiles section; the coverage reports are for Claude's use, not for him to read. His first two examples are in the next section.

## 36. The project intro clip (2026-10-10): designed with Siddarth, built, motion to be confirmed

**Direction (Siddarth, 2026-10-10):** the reports are for Claude; he wants the clips standardised by content type, in the house look, one type at a time. His first example is the **project intro**: the page's hero (title with its expansion and byline) shown with the house animation, then it moves up, followed by the strip of big numbers (on SLUDGE: 2% interactions currently QA-sampled, 340,000 members, 4 FG21/1 vulnerability drivers in scope, 5 bounded agents one manager). This is clip 1 of a project.
**Decided, his answers "1a, 2a":** the name (the text before the dash or the `<em>`) is in the orange block and the expansion stays white; each number counts up from 0 to the page's own value.
**The clip (about 12 s):** the name fades in (1.3 s) and its orange block grows from the left (0.5 s), as in every house title; the expansion fades in (0.8 s); the byline items (label in small caps, value below) appear one after another (0.5 s each); a 1.2 s hold; the title block scales to 75% and moves up to the top (1.0 s); the panel with four cells fades in (0.6 s); the numbers count up, one after another 0.4 s apart, each in 1.0 s (ease out); the usual 3 s end hold. One size for all numbers (the biggest that fits the widest), a caps label under each (up to 3 lines), each number in its page colour mapped to the project's palette. A range such as £3.1k-8.2k does not count up, it fades in. The final text of every number is the page's own string, exactly. The timings are the constants `INTRO` at the top of `clips/draw_figure.py`, to be confirmed after he has watched the clip.
**How it is read:** the browser step takes the first visible `h1`, the header around it, an element whose class says byline, meta or credit (its items split at the first colon into label and value), and the first parent whose children each hold a short value with a digit and a longer label. The strip is no longer read as a card grid. The page's eyebrow ("Living design document") and the long disclaimer paragraph are not in this clip (the disclaimer is for the future Statement clip type). The clip is made only if the page has a byline or at least two numbers. Name: `page01_intro01_<name>`.
Checked 2026-10-10 in a scratch environment with the real fonts: the real SLUDGE page read in a browser (title, 3 byline items, 4 numbers); the whole 12.2 s clip rendered and nine frames looked at (title, block, expansion, byline, move up, counting at 138,481 of 340,000, final); 63 unit tests pass. **Not tested:** on the real Surface and Mac; a page whose hero has no `<em>` or dash (the full title becomes the name); a long name; more than 4 numbers; motion watched in Resolve.

## 37. The intro clip approved, without the byline (2026-10-10)

After watching the first intro clip (section 36) Siddarth said: "give the byline a miss. All else is good. Proceed." So: the byline (Client, Sponsor, Track) is not drawn and is no longer read; the rest is approved as drawn. The clip is now about 10.6 s (title 1.3 s, orange block 0.5 s, expansion 0.8 s, hold 1.2 s, move up 1.0 s, panel 0.6 s, the numbers counting up 2.2 s in all, end hold 3 s). An intro is made only if the page has a title and at least two numbers; the timings are the approved constants `INTRO`. Checked: the whole clip rendered here again and eight frames looked at; 64 unit tests pass. **Not yet seen:** the same clip made by the Surface.

**User profiles (same day, his direction before the design):** two separate clips, one for the internal stakeholders and one for the customer personas, because more content further down the page ties into each of the two groups. The design is next.

## 38. User profiles: two clips (2026-10-10), designed with Siddarth, built, motion to be confirmed

**Direction (Siddarth):** the profiles of a page become two separate clips, one for the internal stakeholders and one for the customer personas, because more content further down the page ties into each group. Each person has a role icon. **Decided, his answers "1a, 2a, 3a":** (1a) the board builds as the people appear, each beat ending as a small card on a board; (2a) a person's icon colour is the colour group of their box in the page's relationship map (SLUDGE Fig 2.1: Governance, Operations, Risk and Cost, and a colour for each customer), and the role tag's own colour if no box has their name; (3a) 28 px for the field text.
**The clips** (`page01_profiles01_internal-stakeholders` about 42 s for 7 people, `page01_profiles02_customer-personas` about 26 s for 4): the group title in the house title motion; then one beat per person: a large circle with the icon (grows, 0.5 s), the name in caps and the role in an outlined chip (0.4 s), the labelled fields one after another (0.5 s each; Goal, Measured by, Resistance, Success for the internal ones; Reality, Resistance, Success for customers; Trustwell has no "Measured by" and none is invented), the Resistance row tinted red, a 1.2 s hold, then the beat leaves and a small card (icon, name, role) appears on the board column at the right (0.5 s). At the end the small cards grow into the full board (internal: 3 columns, the last card centred; customers: 2 x 2) in 0.9 s, then the usual 3 s hold. Field text 28 px, down to 22 px for the whole clip if the longest profile needs it (a Note says so). The timings are the constants `PROFILES`, to be confirmed after he has watched the clips.
**Icons (new in Clips, adopted from the Content Factory's choice):** Phosphor, MIT licence, a curated set of 48 icons in `clips/icons/phosphor/{regular,fill}` with the licence file; a role is matched to an icon by whole words in `clips/icons/concepts.json` (Chairman bank; Compliance shield with a tick; Contact Centre headset; Data database; DPO lock; Finance coins; NED and Risk Chair scales; Life events heart; Resilience eye; Capability mobile phone; Health first-aid kit; more for other roles). A role with no icon gets a circle with the person's initials, never an icon from another set. Filled icons are drawn in the person's group colour.
**How it is read:** a card group in which every card has a head (name, role) and at least two fields that start with a short bold label is a group of profiles (not plain cards). The clip name and title come from the group's own heading ("Internal Stakeholders"), not the section tagline.
Checked 2026-10-10 in a scratch environment with the real fonts: the real SLUDGE page read in a browser (7 and 4 people, all icons found, colours linked to Fig 2.1); the last frame of both clips; 68 unit tests pass. **Not tested:** the full motion watched in Resolve (a render of both clips was made for him); on the real Surface and Mac; a profile whose text is longer than the frame at 22 px; more than 8 people (the board column would be tight).

## 39. The two profile clips approved as presented (2026-10-10)

Siddarth watched `page01_profiles01_internal-stakeholders` (41.8 s) and `page01_profiles02_customer-personas` (24.5 s), drawn in a scratch environment, and said: "both clips are just perfect." So section 38 is approved as drawn, with nothing changed: the beats, the board column, the growth into the full board, the Fig 2.1 group colours, the Phosphor role icons and the 28 px field text. The timings are the approved constants `PROFILES` (do not change them without a new approval on a real clip). **Not yet seen:** the same clips made by the Surface and delivered to the Mac.

## 40. Call-outs and statements: section 03 "Problem Statement" of SLUDGE (2026-10-10), designed with Siddarth, built, motion to be confirmed

**The section:** a headline line (the section kicker), a paragraph, three failure call-outs each about a customer (Dr. Grace Underwood, Percy Vere, Penny Wise), a closing paragraph with a bold sentence about the trust chain (Lord Overdraft and Vetter), the precise problem statement (a call-out: Siddarth's finding), and Fig. 3.1 The Coverage Gap, the drawing that supports the finding. Siddarth's direction: the failures tie back to the customer profile clip (same person, same category, same colour); the finding follows as the conclusion; the graphic supports it.
**Decided, his answers "1a, 2a, 3a":** (1a) two new clips, the failures and then the problem statement; the graphic follows as its own clip (already made; replaced by section 41); (2a) the closing paragraph is a fourth beat of the failures clip, with the two internal badges joined by an arrow; (3a) the finding is a plain large statement with a red rule beneath it.
**His rule for the highlight (standard from now on):** in a problem statement, the highlighted part is the problem, here "structurally cannot scale". Standardised as: **the first "cannot" phrase of the statement, with its adverb and its verb** ("cannot", "can't", "can not"); only if there is none, the first "unable to", "fails to" or "no way to" phrase. "never" is not used ("never goes offline" is good news). So the earlier "no way to evidence" in the same sentence is not highlighted; the first "structurally cannot ..." is, and the second is not. Rule in `clips/edits.py` (`problem_phrase`, tested). It is used for: a statement whose label contains "problem", and (my extension, to be reversed if he wants) the title of a call-out clip: "A compliance function that **can't see** 98% ..." A redo line's `highlight "..."` still overrides.
**The failures clip** (`page01_callouts02_03-problem-statement`): the section's headline line as the title (two lines at 34 or 30 px when long), then one beat per call-out: the person's badge as in the customer clip (Phosphor icon in a circle in the person's group colour, name in caps, role chip), the label ("FAILURE 1 - DISCLOSURE EVAPORATES") in the person's colour, the text at 34 px line by line (0.5 s each); a hold of 1.5 s plus 0.01 s per character; the beat fades out (0.5 s). The closing paragraph is the last beat: the badges of the people it names in the order it names them, an arrow between them, its lead-in as the label, its bold sentence as a headline, the rest at 30 px. The last item stays on screen for the end hold. A beat that names nobody has no badge and takes its colour from the page's call-out colour. About 32 s.
**The statement clip** (`page01_statement02_precise-problem-statement`): the label as the title; the statement at 40 px (down to 30 if long), centred in the room, one line after another (0.7 s each), the problem phrase on an orange block that grows from the left (0.4 s), then a red rule (0.35 s) and the usual 3 s hold. About 12 s. Constants `CALLOUTS` and `STATEMENT`, to be confirmed.
**How it is read:** boxes of class "callout" with a label and a body, per section, in page order, plus the paragraphs around them; coloured call-outs (a colour class) make the beats of one clip, a plain call-out (no colour class) is the section's key statement; a single coloured call-out alone becomes a statement clip, not a clip of one beat. A person is found by name (surname or first name, whole words) among the page's profile people, so the same clip design serves section 11 (Objection Handling: five quotes tied to Redact, Trustwell, Vetter, Ledger and Escalade). The call-outs are no longer read as card grids. On SLUDGE this adds the failures clip, the problem statement, the cost clip of section 05 (3 beats), the objections clip of section 11 (5 beats) and three single statements (sections 01, 04 and 13): he can remove any of them in `parts.txt`.
Checked 2026-10-10 in a scratch environment with the real fonts: the real SLUDGE page read in a browser (the people found for all three failures, the thread's two people in order, the highlight phrases); last frames of the failures, the statement and the objections clips; 74 unit tests pass. **Not tested:** the motion watched in Resolve (full clips were made for him); the Surface and Mac; a call-out with a long body (more than 5 lines at 34 px); other pages' call-out class names (only "callout" is read).

## 41. The finding and its supporting figure in one clip (2026-10-10), designed with Siddarth, built, motion to be confirmed

**His correction:** "the second clip missed the graphic that supports the finding, Fig. 3.1, The Coverage Gap." The statement clip must contain the figure that backs it; section 40's plan (the graphic as a separate clip after the statement) is replaced.
**Decided, his answer "1":** the statement moves up and shrinks, and the drawing builds below it, in the same clip (the same move as the approved intro clip).
**The clip:** the statement plays as in section 40, holds 1.2 s, then moves up to 240 px from the top and shrinks to 70 % over 1.0 s (the highlight block stays behind the text); the figure then builds with its normal motion in the room below (x 96 to 1824, from 40 px under the statement to 960 px), and the clip ends on the usual 3 s hold. No second title, no source line, no focus pass inside the embedded part. Constants: `STATEMENT` (`hold_s`, `move_s`, `scale`, `top_to`), to be confirmed on a real clip.
**How it is read:** `html_parts.js` notes, for each call-out, the label of the `.figure` that is its next sibling; `htmlparts.link_statement_support` matches it to the drawing with the same label and sets `support` on the statement. A call-out with no figure right after it is unchanged. On SLUDGE this links statement 01 to Fig. 1.1, 02 to Fig. 3.1 and 03 to Fig. 4.1 (so these three statement clips now carry their drawing). The standalone drawing clips are still made as before.
**How it is drawn:** the drawer swaps the figure, the room and the kind for the supporting drawing and runs its own drawing code (`EMBED`), so the drawing looks exactly as in its own clip, only in a smaller room. Checked: the standalone figures 1, 3 and 5 are pixel-identical to before the change.
**Not tested:** the clip has not been drawn on the Surface; the drawing is smaller than in its own clip (the room is shorter), and a statement of many lines leaves less room, in which case the drawing shrinks to fit. Fig. 4.1 and Fig. 1.1 inside their statements were not looked at as video.
**Source structure:** from this section on, the rules the page must follow are kept in `docs/source-document-structure.md`, updated with each content type.
**Changed after his first look (2026-10-10):** "lose the title of the image, no need for Fig 3.1": the caption above the drawing is removed; the drawing starts 40 px under the statement. Not rendered again by his choice.

## 42. As-Is Architecture: table, statement and figure in one clip (2026-10-10), designed with Siddarth, built, motion to be confirmed

**His request:** for the section "As-Is Architecture" he wants one clip with the table, the statement and the architecture diagram; Claude chooses the transitions best suited to go from table to text to graphic; the table's System column gets icons.
**Standard that follows (a section clip):** a section with exactly one table and then a statement backed by a figure (section 41) is drawn as **one clip**, `page01_sequence03_as-is-architecture`, in the page's order. It replaces the separate table clip and statement clip of that section; the drawing's own clip is still made. One title for the whole clip: the section heading without its number, last word on the orange block.
**Transitions chosen:** table to statement: the table leaves upward (drifts up 0.25 of a unit while fading, 0.8 s), then the statement's label and lines fade in one after another; a clean hand-over, because the table is a block of small text and the statement is text again, and the upward drift reads as "moving on". Statement to figure: the approved move of section 41 (the statement shrinks to 70 % and moves up, the drawing builds below). The statement has no title of its own here, so its label (the call-out's label) sits above it in small vermilion capitals and moves with it. Constants: `SEQUENCE` (`out_s` 0.8, `drift` 0.25), `STATEMENT`; to be confirmed on a real clip.
**Icons in a table (standard):** if every body row of a table's first column names something with a Phosphor icon (`concepts.json`), the column gets a round mint badge with the icon before each name, and the text is indented (layout, widths and row heights allow for it). If one row has no icon, the table has none (no half-iconed columns). Concepts added: member app and app (phone), CRM (headset), core banking and banking (bank), QA and sampling (magnifying glass). SLUDGE: Member App, Contact Centre CRM, Core Banking Platform, QA Sampling Tool all matched.
**How it is read:** `html_parts.js` notes, in the section's flow, where a table sits; `build_callouts` marks a statement that follows exactly one table (`table_before`); after the figure link, `htmlparts.link_sequences` builds the `sequence` figure holding the table and the statement as its stages and removes their own clips. The drawer runs each stage through its own drawing code (`embed`), so each part looks as in its own clip.
**Checked** in a scratch environment with the real fonts (28.5 s, drawn here, not on the Surface): the real page read in a browser (the sequence found, four icons matched), frames of the table with icons, the hand-over, the statement and the final frame; the table, statement and drawing clips drawn alone are pixel-identical to before; 73 tests pass. **Not tested:** the Surface; other pages with a different order (figure before table, two tables in one section are not turned into a sequence).

## 43. The section clip approved as presented (2026-10-10)

Siddarth watched `page01_sequence03_as-is-architecture` (28 s, drawn in a scratch environment) and said: "looks great. lock it in." Sections 41 and 42 are approved as drawn: the `STATEMENT` constants (hold, move, scale, top_to, mark and label timings) and the new `SEQUENCE` constants (table leaves upward 0.8 s, drift 0.25) are locked and listed as approved in `CLAUDE.md`; they change only with a new approval on a real clip. The statement-with-figure move (section 41) is approved with them. Still not drawn by the Surface.

## 44. Cost of Non-Compliance: table, two statements and a figure in one clip (2026-10-10), designed with Siddarth, built, motion to be confirmed

**His request:** the section as one clip: the table, two statements to highlight, then the graphic. **Decided, his answer "1":** the two statements are "Read twice, the closest real mirror of section 4's failure mode" and "Combined exposure estimate"; the "Illustrative estimate" call-out is not drawn; Fig. 5.1 follows the combined exposure, which it plots. The paragraphs between (fines total, base rate, revenue derivation) are not drawn.
**Standard that follows:** the page says which call-outs are the statements, with `data-clip="statement"` on the call-out. In a section that has any marked call-out, only the marked ones are drawn (as statements, whatever their colour) and the others are left out and named in a note; there are no beats clips in such a section. A section clip is now: one table, then one or more statements, the last one backed by a figure (the figure directly after it); the statements play one after another, each leaving upward (the table to statement hand-over of section 42) except the last, which keeps the section 41 move into the figure.
**Highlight:** only the problem rule of section 40 exists. A statement that is not about a problem has no highlight; Siddarth did not want a rule for it now (2026-10-10): "i'm not sure how consistent it is across projects". (The "last bold phrase" idea tried on the first clip is removed.)
**The SLUDGE page needs two attributes:** `data-clip="statement"` on the blue call-out ("Read twice...") and on the coral one ("Combined exposure estimate") in section 05. The clip below was read from a copy of the page with those two attributes; the page as it stands today gives a beats clip for this section instead.
**Table:** no icons here: the first column holds firm names (TSB Bank plc, HSBC UK, Volkswagen Financial Services), and the rule of section 42 gives icons only when every row matches one.
**The clip** (`page01_sequence04_cost-of-non-compliance`, 27.8 s): the title "Cost of Non-Compliance", the table (5 columns), the first statement, the second, then the second moves up and shrinks as the line chart (Fig. 5.1) draws below it. Checked in a scratch environment with the real fonts: the page read in a browser, six frames looked at; 76 tests pass. **Not tested:** the Surface; the page without the two attributes; a section with a table and statements but no figure after the last one (it stays separate clips).

## 45. The Cost of Non-Compliance clip approved; two lessons for the source page (2026-10-10)

Siddarth watched `page01_sequence04_cost-of-non-compliance` and said "the clip looks good, lock in." Section 44 is approved, and the `STATEMENT` and `SEQUENCE` constants stay locked. **No highlight rule for statements outside the problem rule:** the bold-phrase highlight is taken out of the code and the source record ("lets not write a rule for this right now, I am not sure how consistent it is across projects").
**His lesson for the source page:** the "Illustrative estimate" call-out of that section (a calculation with its method) "should have been an image": a derivation or a worked calculation belongs in a figure of the page, not in a call-out, so it becomes a graphic clip and the call-outs stay statements. Written into `docs/source-document-structure.md`.

## 46. User Stories: the board becomes the story map (2026-10-10), designed with Siddarth, built, motion to be confirmed

**His design:** the clip starts from the board that ends the internal-stakeholders profiles clip. The first container (Lord Overdraft) expands and lists his story; as it goes back onto the board it gets its number and the acceptance criteria (AC) written on the card. The same for every stakeholder with a story (7 on SLUDGE: the first, then six repeats). At the end the board gives way to the section's figure: the numbers stay on screen while everything else fades, and they assemble into the figure. **Added by him:** "include their icons in the figure": each number in the story map has its person's icon beside it.
**The clip** (`page01_stories01_user-stories`, 58.5 s on SLUDGE): frame 0 is the last frame of the profiles clip (same board, same title "Internal Stakeholders"; the board comes from `board_geometry`, shared by both clips, and the last frame of the profiles clip is pixel-identical after the refactor); the title changes to "User Stories" (the section heading without its number). Per story: the other cards dim (0.35 s), the card grows into a panel in the middle (0.9 s) showing the icon, name, role and the story as written, held for 1.0 s + 0.015 s per character, goes back to its slot (0.9 s), the others come back, and the number chip (top right) and the AC (up to four lines, 15 px) appear on the card. At the end: the numbers stay with the title, everything else fades (0.8 s) while the four stage boxes of the story map (INGEST, DETECT, REVIEW, REPORT) fade in; the numbers fly into their stage (0.9 s, staggered), their person's icon grows beside each, the owners (as written on the page) and the arrows between stages appear; 3 s hold. The figure's label and its note under the figure are not drawn. Constants: `STORIES`, to be confirmed on a real clip.
**How it is read:** a card group in which every card has an id and a name (`US-01 · Lord Overdraft`), at least one text, and a last line that starts with AC is a group of stories (`htmlparts.story_cards`, not a plain cards clip); `html_parts.js` notes the figure right after the group (its label and its repeated boxes with their lines); each box needs a stage name and the story numbers (`US-04`, `US-02 · US-05`), and its last line without numbers is the owners. `link_story_people` ties each story to its person on the profiles board with the most matching names (name words, at least two when the person has two); people, colours, icons and title come from that profiles clip. A story whose person is not on the board is left out with a note; no board means no stories clip (note).
**Source structure:** written into `docs/source-document-structure.md` (section 3b).
**Checked** in a scratch environment with the real fonts (58.5 s, drawn here, not on the Surface): the page read in a browser (7 stories, 4 stages), frames of the start, the title change, the panel, the board with numbers and AC, the fade and the story map; tests pass. **Not tested:** the Surface; a page with stories but no figure after them (the clip then ends on the board, 3 s hold); stories from people who are not on a profiles board; AC longer than four lines.

## 47. The stories clip approved; Proposed Design: story map, five agents and two drawings in one clip (2026-10-10), designed with Siddarth, built, motion to be confirmed

**Approved:** Siddarth watched `page01_stories01_user-stories` (58.5 s) and said "good, lock it in." Section 46 is approved as drawn; the `STORIES` constants are locked (listed in `CLAUDE.md`).
**His design for section 07:** one clip that starts from Fig 6.1 (the story map the stories clip ends on) and expands, in transition, into the section's first figure, the five bounded agents ("Fig 7.0", it has no label on the page); do not list ADRs in the figure; highlight each container in the red/orange we use, one agent at a time; leave room at the bottom of the frame for text he layers in Resolve later; then the agents make way for Fig 7.1 (Layered Architecture) and then Fig 7.2 (Component Diagram).
**The clip** (`page01_sequence07_proposed-design`): frame 0 is the last frame of the stories clip (title "User Stories", the four stages with numbers, icons and owners); the title changes to "Proposed Design"; the story map fades while its four stage boxes grow into the five agent boxes (1.1 s; the fifth grows in); each box shows its number (red), its name in capitals (up to two lines) and its owner as written on the page, with arrows between; then each agent in turn takes the red/orange (the fill of the title blocks, 0.4 s, held 1.0 s) and gives it up to the next; then the boxes leave upward (the hand-over of section 42) and Fig 7.1 builds, then Fig 7.2 the same way. **The bottom of the frame (below 790 px, 27 %) is left empty in all the parts** so text can be laid in later; the drawings are drawn smaller to fit above it. Constants: `CHAIN`, to be confirmed.
**ADRs are not shown (standard):** a reference such as "ADR-01, 07" after an owner is taken out of every pipeline box (`ADR_REF` in `htmlparts.py`).
**How it is read:** a card group whose cards each start with a number, then a name, then an owner is a pipeline (not a cards clip); the drawings under the same section heading follow it in page order (the drawings are still made as clips of their own, as with the statement figures); if a stories clip with a story map comes earlier in the page (the nearest lower section number), the chain starts from that map, otherwise it starts with the boxes. The page's own colours for the agents (amber for the Manager, purple for Governance) are not used: all boxes are neutral until highlighted.
**Source structure:** section 7 of `docs/source-document-structure.md`.

## 48. Proposed Design, changes after the first look; vertical text in drawings (2026-10-10)

**His request:** in Fig 7.2 at the end, after all the containers have populated, hold and highlight each agent container briefly, one after the other.
**Built:** the last drawing of a chain clip holds 1.0 s after it has drawn itself, then each box named like a step of the pipeline (Ingest, Detection, Manager, Escalation, Governance Agent, in the pipeline's order) takes the red/orange for 0.35 s plus 0.8 s hold, and gives it up to the next (the same look as the agents in the pipeline, `CHAIN` constants `agent_hold_s`, `agent_hl_s`, `agent_each_s`). A step with no box of that name in the drawing is skipped with a note. The "focus" pass of the drawing (dimming all but the dashed fallback path) is still not drawn inside a chain clip, as in statement clips.
**His finding:** in the source the bands "Governance and Security" and "Observability" of Fig 7.1 have their text written vertically, but the clip wrote it horizontally across the narrow bands. **Standard from now on:** a text that the page rotates by a quarter turn (`transform="rotate(-90 x y)"`) is drawn rotated the same way, along its band, shrunk to the band's length if needed, reading bottom to top for -90. `read_page.py` records `rotate` on the text, the drawer's box card rotates it; boxes with one rotated text only. Other angles and rotated text that is not in a box are not handled (still drawn level).
**Checked** in a scratch environment with the real fonts: Fig 7.1 last frame (both bands read bottom to top inside the bands), Fig 7.2 drawn alone with the five highlights in a row (frames), the other drawings unaffected (the rotation only applies to rotated text); unit tests pass. **Not tested:** the whole chain clip with the new highlights drawn by the Surface; text rotated by other angles.

## 49. Proposed Design approved; Simulation unchanged; Success Metrics as one clip (2026-10-10), designed with Siddarth, built, motion to be confirmed

**Approved:** Siddarth watched the Proposed Design clip with the agent highlights at the end of Fig 7.2 and said "lock it in." Sections 47 and 48 are approved as drawn; the `CHAIN` constants are locked (listed in `CLAUDE.md`). **Simulation:** "we keep simulation the way it is, no changes there": section 08 stays as approved in section 34.
**His design for section 09:** one clip with the two tables, one graphic with two graphs, and the Human Oversight text under the graphic.
**The clip** (`page01_sequence09_success-metrics`, name by the id `dash-09`): the title "Success Metrics"; table one ("Coverage and Compliance") with its heading as a small red label above it, then (the table leaves upward, section 42) table two ("Explainability, per tier") the same way; then the graphic: the two graphs side by side, each with its caption above it ("Vetter, operational", "Overdraft, systemic"), the first drawn in the left half, the second in the right half, each with its normal motion; then under them the heading "Human Oversight" in the small red label and its paragraph at 28 px, line by line. The two graphs are drawn as the drawings they are, so they look as in their own clips, in smaller rooms.
**Standards that follow:** (1) in a section clip a table shows its own heading above it, unless that heading is the section's own title (as in sections 04 and 05); (2) a section with tables, then a figure whose graphs sit side by side (two or more drawings inside one `figure`, each with a caption just before it) becomes one clip; the graphs are matched to their drawings by their captions; (3) a paragraph marked `data-clip="text"` is drawn under the graphs, with the heading just before it in the page; without the mark no text is drawn (Claude's choice, in the spirit of `data-clip="statement"`: the page says what is drawn); (4) the section's tables are not made as clips of their own, the graphs still are.
**The SLUDGE page needs one attribute:** `data-clip="text"` on the paragraph under "Human Oversight" (section 09). The clip was read from a copy of the page with it.
**Not tested:** the Surface; more than two graphs side by side (laid out in equal columns, not looked at); a section with several marked texts (only the first is drawn); a text before the tables on the page (drawn under the graphs all the same).

## 50. Success Metrics approved with one fix; ADRs and Objection Handling skipped; Cost Analysis (2026-10-10), designed with Siddarth, built, motion to be confirmed

**Approved:** "no need to render again, lock it in": section 49 is approved with the fix below.
**His fix:** the first graph's text ("97.4%", "coverage this quarter") was cut by the line: "move the text left, never to cross any graph line." In the source the two texts sit at the top left of the panel (x 20), but the drawing centred the text of every box in the box. **Standard:** a box that holds a chart (a line or marker inside it and no other box) is a panel; its texts stay where the page puts them, as labels (`panel_labels` in `read_page.py`). Checked on the SLUDGE page: only the Vetter graph has such a box; the other drawings are unchanged (the same test was run over all drawings). The number stays at label size (up to 20 px); making a headline number bigger was not asked.
**Skipped for now (his decision):** section 10 (Architecture Decision Records) and section 11 (Objection Handling): "I can't think of a good way to render them in video or image." They stay as the clips they are today (cards and a table) and get no designed clip; to be taken up when he has an idea.
**Cost Analysis, his design:** a table, then a numerical graphic, followed by a chart; all one clip.
**The clip** (`page01_sequence10_cost-analysis`): the title "Cost Analysis"; the table of the agents' costs (the total row as the page has it); the table leaves upward (section 42); the numerical graphic: the two numbers of the page's number grid ("3.1k to 8.2k" running cost in the mint, "2.0m to 2.6m" cost of inaction in the red), each with a short rule, the number at 76 px and its label under it; then, as with a statement (section 41), the numbers shrink to 70 % and move up and Fig 12.1 (Running Cost vs. Cost of Inaction) builds below them. The paragraphs of the section (rate of the model, coverage-per-pound and its caveat) and the note under the figure are not drawn.
**How it is read:** a card group in which every card is two blocks, a big number (a digit in it, at least 1.5 times the size of the label) over a small label, is a grid of numbers, not a cards clip (`htmlparts.stat_cards`); the colour of the number is the colour of its group (the project's colour groups). The figure that follows the grid on the page (up to three siblings later, the paragraphs in between are skipped) backs it; the section's table, if it comes before the grid on the page, starts the clip (the same sequence as section 42, a grid of numbers playing the part of the statement). Numbers are not counted up (they are ranges).
**Not tested:** the Surface; a grid of one number or of more than four; numbers that need a count-up; a table after the grid.

## 51. Cost Analysis: the contrast between the two numbers (2026-10-10)

**His request:** make the second part of the chart, "cost of inaction", orange; "must highlight the contrast in image as well." No new render asked.
**Standard:** a grid of numbers with a chart that compares them (section 50) draws the contrast in the numbers and in the chart: a number whose colour is in the red family (hue near red, saturation 0.55 or more: `look.is_red_family`) is the house orange, in the number and in every part of the chart that has the same colour; the other numbers are mint, drawn as strong as the orange (`look.MINT_SOLID`: a solid mint fill, not an outline), so neither side looks weaker. SLUDGE: running cost mint (a solid dot), cost of inaction orange (a solid long bar). Only the clips of a grid of numbers with its chart are affected; colour groups of every other clip are unchanged (a project-wide hue rule was tried on paper and rejected: it would have changed the colours of the intro, Fig 4.1 and Fig 5.1, which are approved).
**Checked** on the last frame of the Cost Analysis clip (numbers and chart), tests pass. Not rendered as a video, by his choice.

## 52. Roadmap skipped; the Stakeholder Deck in the style of the simulation (2026-10-10), designed with Siddarth, built, motion to be confirmed

**His direction:** skip Roadmap for now; the last section, the Stakeholder Deck, "follows the same style as the simulation."
**The clip** (`page01_deck01_stakeholder-deck`): the simulation's layout: the title "Stakeholder Deck"; the row of the seven slide buttons of the page ("1 . The Gap" to "7 . Path and Ask") stays on screen like the simulation's personas, with a panel under it; for each slide in turn its button lights (mint outline, the others dim, a small pulse, exactly the simulation's `SIM` constants), and in the panel the headline (display capitals, 46 px), the sub-line (28 px), the text (28 px) and the presenter note (22 px, in the amber of the simulation's warnings) fade in one after another; held for 1.0 s plus 0.012 s per character; the next slide's button lights while the last slide's text fades out. Constants: `DECK`, to be confirmed.
**Choices Claude made, to be confirmed:** (1) the presenter notes ("Say the caveat yourself, unprompted") are drawn, in amber, because they are on the page and the simulation style has its amber lines; they can be dropped; (2) a headline in brackets, such as "(no headline, this is the live run)" on slide 5, is a placeholder: no headline is drawn and the text becomes the main line; (3) slide text is drawn as written, up to five lines of text and two of sub-line.
**How it is read:** `html_parts.js` reads each `.carousel`: its `.slide-btn` buttons and its `.slide-panel` panels (`.slide-headline`, `.slide-sub`, `.body-text`, `.slide-note`), also the panels that are hidden on the page. Like the simulation, this works for pages built this way; another deck markup is not read.
**Not tested:** the Surface; a deck of many slides (the buttons wrap onto more rows); slides with more text than the panel (a note says so); decks of another markup.

