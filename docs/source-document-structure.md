# How a source document must be structured for Clips

**Status:** living record, started 2026-10-10 at Siddarth's request ("I will have to standardise the source documents to meet this structure we are establishing"). It lists what the page must contain so that Clips finds each item and gives it the right clip. It grows with each content type designed with him. Each rule names the decision record section it comes from. Content types not designed yet are listed at the end as open.

**The principle:** Clips never invents. Every word in a clip is on the page. An item that does not follow a rule below is either left out (and listed in `parts.txt`) or drawn the plain way. Following the rules means fewer surprises and fewer wasted clips.

## 1. General rules

1. One page is one project. The page title is "Name, then a dash, then what it stands for" (the text before the dash names the project in every clip).
2. Visible text only. Anything hidden (not shown in the browser) is not read.
3. To keep a block out of the clips on purpose, put `data-clip="skip"` on it.
4. Text is drawn as written. Do not rely on a picture, a hover or a script to say something that matters; Clips reads the page's text.
5. Use plain hyphens and commas in your own new text if you want the clips free of long dashes; text already on the page is drawn as it is (the factory rule of no em dashes applies to what Claude writes, not to the page).
6. Give every section a heading (`h2` or `h3`) and, for a headline line, a `.section-kicker`.

## 2. Project intro (record sections 36, 37)

- The first visible `h1` is the title: the project name, then the expansion in an `<em>` (or after a dash). The name gets the orange block.
- A strip of numbers in the hero: each has a value and a label (and a colour). Each counts up from 0 to its value, so write the value as a number with its unit (for example `98%`, `7`, `~40,000`).
- A byline (Client, Sponsor, Track) is not drawn; it can stay on the page.

## 3. People: user profiles (record sections 38, 39)

- One card per person. The head of the card holds the name and the role. Below it, at least two fields, each starting with a short **bold label** (for example Goal, Fear).
- Two kinds of people go in two separate card groups (internal stakeholders, customer personas), each with its own heading, because later content ties back to each group.
- A role should contain a word from the icon list (`clips/icons/concepts.json`, for example regulator, advisor, customer, engineer); without one the person gets a circle with initials.
- A person's name must be written the same way wherever the page refers back to them (the failures link to the profiles by name).

## 3b. User stories (record section 46)

- **One card per story**, in one group (same tag and class): first line `ID · Person name` (for example `US-01 · Lord Overdraft`, the name as on the profile card), then the story text, then a last line that starts with `AC` (the acceptance criteria). The people must be on a profiles board of the page (section 3); the stories clip begins on that board.
- **Directly after the last story card put the story map**: a `figure` whose boxes (same tag and class, one per stage) each hold a **stage name**, the **story numbers** it contains as written on the cards (`US-02 · US-05`) and, last, the owners. Each number must exist on a story card. Without such a figure the clip ends on the board.
- The page's own order of the stories is the order of the clip.

## 4. Call-outs, statements and the figures that support them (record sections 40 and 41)

- A call-out is a box of class `callout` with a label element (class contains `label`) and a body element (class contains `body`).
- **Coloured call-outs** (a colour class next to `callout`): two or more in one section become the beats of one clip. A beat that is about a person starts its label or text with that person's name as on the profiles. One coloured call-out alone becomes a statement.
- **Plain call-out** (no colour class): the section's key statement, one clip of its own. If its label contains the word "problem", the problem phrase is highlighted: write the problem with "cannot", "can't", "can not", "unable to", "fails to" or "no way to" (for example "structurally cannot scale"). The highlight is the first such phrase with its adverb and verb. Do not use "never" for a problem.
- A paragraph (`body-text`) right after the last coloured call-out, with one **bold sentence**, becomes the closing beat of that clip (label = the text before the bold, headline = the bold sentence, supporting text = what follows).
- **The supporting figure:** put the `figure` block (with its `figure-label`) **immediately after the call-out it supports**, with nothing between them. That figure is then drawn inside the statement clip, below the statement. Its label must be the same text as on the figure, for example "Fig. 3.1, The Coverage Gap". A figure placed anywhere else is only its own clip.
- Put a figure after a statement only when it is the evidence for that statement. Every plain call-out followed by a figure will pull that figure in.

## 4b. A section that becomes one clip: table, statement, figure (record section 42)

- Inside one `section`, in this order: **one** `table`, then a call-out that is the section's key statement (a plain one, or a single coloured one), then the `figure` for that statement right after it (section 4's rule). Order matters; with the figure before the table, or two tables in the section, you get separate clips instead.
- The title of the clip is the section's `h2` without its number. The call-out's label is drawn as the small label above the statement.
- Tables: if the **first column names things** (systems, tools, roles), give each row a name that contains a word from the icon list (`clips/icons/concepts.json`: app, CRM, contact centre, banking, QA, data, security, audit and so on). If every row matches, the column gets icons; if one does not, the column has none, so check the names.

- **Several call-outs in a section:** put `data-clip="statement"` on the ones to be drawn as statements; the rest of that section's call-outs are left out. Without any mark, two or more coloured call-outs are drawn as a beats clip (section 4), one is a statement. The figure that backs the section's last statement goes right after that call-out. The statements play in page order, between the table and the figure (record section 44).
- **A calculation or derivation** (an estimate with its method, a worked example) goes in a **figure** (an image on the page), not in a call-out; a call-out is a statement, something to read and highlight. (Siddarth's lesson, 2026-10-10, from the Illustrative estimate in section 05.)
- Highlight: only the problem rule above. No other highlight rule exists yet.

## 5. Drawings (existing, records 16 and following)

- **Vertical text** in a band: write it as `transform="rotate(-90 x y)"` on the `text` inside the band's `rect`, and it is drawn along the band (record section 48). Only quarter turns are read.

- Inline `svg` with a `figure-label` ("Fig. 3.1, Title") and an optional `figure-sublabel`. Text inside the drawing is real `text`, not outlines. A drawing with fewer than two shapes is left out.
- Colour the shapes with colours the page already uses; the same colour means the same group in every clip of the project.

## 6. Simulations (record sections 33, 34)

- A `.sim-box` with `.scenario-btn` buttons, `.sim-stage` stages, and a global `scenarios` in the page's script. The blocked rule is a comment line containing `failed-grounding` (lower case). A simulation built another way is listed and not drawn.

## 7. Tables and card sets (records 20 onwards)

- A real `table` with a header row, or a repeated card block (same tag and class, two or more). Keep the first text of each card short (a name), then at most three short lines; long paragraphs inside cards are not drawn.

## 6b. A pipeline of steps followed by drawings (record section 47)

- A group of boxes (same tag and class, three or more), each with: the **step number** (`01`), the **name**, then **who owns it** (the owner text may carry decision-record references like `ADR-01, 07`; they are not drawn). Put them first in their section, then the section's drawings (`svg` with a `figure-label`) in the order you want them. All of it becomes one clip; if a user-stories section with a story map comes before, the clip starts from that map.
- A figure that is not meant for the clip goes under `data-clip="skip"`. Text between the figures (the h3 headings and paragraphs) is not drawn.
- In such a clip the last drawing's boxes that are named like the steps (for example "Ingest Agent") are highlighted one after the other once the drawing is complete: name the boxes the same as the steps.
- The bottom 27 % of such a clip is kept empty for text you add later in Resolve.

## 6c. Tables, then a figure of graphs, then a text (record section 49)

- In one `section`: one or more `table`s (each with a heading, `h3` or similar, just before it: it is shown as the table's label), then **one `figure` that holds two or more `svg` graphs side by side, each with a caption element just before its svg** (for example `<div class="subsection-heading">Vetter, operational</div><svg>...`). Each graph must be a drawing the page already has (an `svg` with at least two shapes).
- A paragraph to be shown under the graphs gets `data-clip="text"`; the heading just before it (an `h3`/`h4` or an element whose class contains `heading`) is shown with it. Only the first marked text of a section is drawn.
- The section's own paragraphs, headings and kicker are not drawn.

## 6d. Table, numbers, chart (record section 50)

- In one `section`: a `table` (heading = the section's), then a **grid of numbers**: a group of cells (same tag and class, two or more) each holding **a big number and, under it, a short label** (the number at least 1.5 times the label's size, with a digit in it); give the number its colour class (teal, coral and so on): the colour is kept. Directly after the grid, or after one or two paragraphs, the **figure** that backs the numbers (an `svg` with a `figure-label`). The paragraphs and the note under the figure are not drawn.
- Numbers shown as ranges (`£3.1k to 8.2k`) are shown as written; they do not count up.
- **Charts in a panel:** if the figure has a box with a line (chart) in it, text written inside the box stays where you put it on the page (top left, for example), it is not centred. Keep the text away from the line.
- **Not drawn at all, for now:** a section made of a long table of decisions (ADRs) and a table of objections have no designed clip yet.

## 6e. The stakeholder deck (record section 52)

- A `.carousel` with a row of `.slide-btn` buttons (the text on each button is its name, for example `1 . The Gap`) and one `.slide-panel` per slide, each with `.slide-headline`, optionally `.slide-sub`, text in `.body-text` and a presenter note in `.slide-note`. Hidden panels are read too. The clip shows them in the style of the simulation.
- A headline that is only a placeholder in brackets, `(no headline ...)`, is not drawn.
- Presenter notes are drawn (in amber); if they should not be in the video, take the `.slide-note` out of the carousel or put it under `data-clip="skip"`.

## Open (not designed yet, so no rule yet)

Numbers beyond the intro strip, other card sets (what makes a card set a "list of principles" or "options"), tables as a type, charts and timelines, process steps, quotes. The rules will be added here as each is designed.
