# Clips

Turns a web page into separate silent Manim clips that assemble step by step. The Mac controls; the Surface computes.
Design: `clips-decision-record` in the project.

Built so far (2026-10-06):

- `clips/read_page.py`: reads a saved page; finds its colours, fonts and SVG figures. Writes `page.json`.
- `clips/browser_read.py`: opens the page in headless Chromium (run with `~/measure-env/bin/python`) and records the style the page's CSS gives each shape.
- `clips/pages.py`: finds the pages of a project from its landing page, numbers them, names the clips.
- `clips/draw_figure.py`: redraws one figure exactly as on the page (boxes, arrows, circles, line charts, markers), assembling in the order of the figure's code.
- `clips/render.py`: draws each figure once, then makes a solid MP4 and a transparent ProRes 4444 from that drawing.

- `clips/run.py`: the Surface side of the `clips` command: downloads the page, fetches its fonts, reads, draws, and
  waits after each clip until the Mac has collected it.
- `bin/clips`: the command on the Mac.

Use, typed on the Mac:

    clips <link>      start a run; for a project of several pages the list is shown for approval first;
                      clips arrive in ~/Movies/Clips/<project name>/ as page01_fig01_<name>_solid.mp4 and _clear.mov
    clips status      what the run is doing
    clips redo <p> [c] redraw only some clips of project <p>: the clips listed in its redo.txt, or the one clip <c>.
                      A line can end with edits, each after a |:  hide kicker, subline, source  /  highlight "Two Words"  /  fill  /
                      size +1 "Some text"  /  scale 120%  /  text +2   (see clips/edits.py)
                      Every clip also gets the defaults of defaults.txt (no kicker, subline or source; see the record).
    clips kill        stop the run that is active (asks first); finished clips are kept and still copied
    clips approve     after a text file of card grids and tables has opened: delete the lines you do not want, save, then type this

The page name is the last part of the link in lower case (the site name if there is none). A link that contains
`?` or `&` must be typed inside single quotes. One run at a time. Log: `~/Movies/Clips/clips.log`.

The stages can still be run by hand on the Surface, from this folder, with `~/clips-env/bin/python`:

    python -m clips.read_page page.html page.json
    python -m clips.render page.json outdir [figure-01 ...]

`tools/measure_browser.py` measures the browser on a page (memory, time, temperature).

Not built yet: templates for what is not a figure (tables, cards, stat strips, charts drawn by script, the simulation), Gemma drafting, the approval file, the waiting list.
