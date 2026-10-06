# Clips

Turns a web page into separate silent Manim clips that assemble step by step. The Mac controls; the Surface computes.
Design: `clips-decision-record` in the project.

Built so far (2026-10-06):

- `clips/read_page.py`: reads a saved page; finds its colours, fonts and SVG figures. Writes `page.json`.
- `clips/draw_figure.py`: redraws one figure exactly as on the page, assembling in the order of the figure's code.
- `clips/render.py`: draws each figure once, then makes a solid MP4 and a transparent ProRes 4444 from that drawing.

- `clips/run.py`: the Surface side of the `clips` command: downloads the page, fetches its fonts, reads, draws, and
  waits after each clip until the Mac has collected it.
- `bin/clips`: the command on the Mac.

Use, typed on the Mac:

    clips <link>      start a run; clips arrive in ~/Movies/Clips/<page name>/
    clips status      what the run is doing

The page name is the last part of the link in lower case (the site name if there is none). A link that contains
`?` or `&` must be typed inside single quotes. One run at a time. Log: `~/Movies/Clips/clips.log`.

The stages can still be run by hand on the Surface, from this folder, with `~/clips-env/bin/python`:

    python -m clips.read_page page.html page.json
    python -m clips.render page.json outdir [figure-01 ...]

Not built yet: templates for what is not a figure, Gemma drafting, the approval file, the waiting list.
