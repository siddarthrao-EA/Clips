# Clips

Turns a web page into separate silent Manim clips that assemble step by step. The Mac controls; the Surface computes.
Design: `clips-decision-record` in the project.

Built so far (2026-10-06):

- `clips/read_page.py`: reads a saved page; finds its colours, fonts and SVG figures. Writes `page.json`.
- `clips/draw_figure.py`: redraws one figure exactly as on the page, assembling in the order of the figure's code.
- `clips/render.py`: draws each figure once, then makes a solid MP4 and a transparent ProRes 4444 from that drawing.

Run on the Surface, from this folder, with `~/clips-env/bin/python`:

    python -m clips.read_page page.html page.json
    python -m clips.render page.json outdir [figure-01 ...]

Not built yet: the `clips` command on the Mac, Gemma drafting, the approval file, templates for tables and numbers,
the waiting list, automatic font download, clip-by-clip delivery.
