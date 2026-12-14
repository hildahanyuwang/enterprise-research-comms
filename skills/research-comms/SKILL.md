---
name: research-comms
description: Turn research material into finished, designed communication products. Point it at a folder holding a report, a workbook, a CSV, a PDF or a link, and it reads the material, computes candidate findings with their evidence, agrees an editorial line, and produces the actual files: a research article, a two-page brief, charts, an editorial infographic, a self-contained interactive scrolling story, LinkedIn carousel frames, social cards, a newsletter, a slide deck and a browsable publication folder. Use when someone has data or a study and needs it communicated, when they ask for a data story, research brief, infographic, chart, social assets, carousel or newsletter from a dataset, or when they hand over a PRODUCTION_BRIEF.md to execute. Not a chart-styling helper: it owns the path from material to published folder, and the composition as well as the numbers.
---

# Research communications, end to end

Someone has research. They need it to reach readers who will not open the dataset.
That path has five steps, and this skill walks all five without the user learning the
toolkit underneath.

**The division of labour is the whole point.** Arithmetic, rendering and export are
done by `erct`, a tested Python package. You do not compute values, draw charts, lay
out pages or write HTML. You read the material, propose and agree the editorial line,
write the prose, and choose the shapes. If you find yourself about to calculate a
percentage or hand-write an SVG, stop: there is a command for it, and a number you
produce yourself is a number nobody can check.

## Before anything

Confirm the toolkit answers:

```bash
python -m erct comms
```

Nothing? It is not installed or not importable. Either `pip install -e <toolkit path>`,
or set `PYTHONPATH` to the toolkit folder for the session. Say so plainly and stop;
do not fall back to drawing things yourself.

## Two ways in

**Interactive.** The default. Read the material, come back with candidate findings and
a recommended angle, agree it with the user, then produce. Use this unless a brief
already exists.

**Production brief.** A `PRODUCTION_BRIEF.md` is already in the folder, written by the
user, a colleague or another model. Validate it, produce from it, report what came out.
Do not relitigate the editorial decisions it contains; if something in it is wrong or
impossible, say which line and why.

```bash
python -m erct comms check PRODUCTION_BRIEF.md    # valid? what will it make?
python -m erct comms run   PRODUCTION_BRIEF.md    # produce, then assemble
```

The brief's schema is in `reference/production-brief.md`. Read it before writing one.

## The five steps

### 1. Read the material

```bash
python -m erct comms inspect <folder> --json run/materials.json
```

This reports every file, its structure, its numeric and grouping columns, and the
problems that will break the next step: a header that is not on row 1, values stored as
text, a sheet that is long format, mixed survey years, negative values, missing codes.
Read the warnings. They are the difference between a figure and a wrong figure.

Then read the documents yourself. A PDF or a report tells you the definitions, the
population, the survey design and the caveats, and none of that is in the CSV. If the
folder has a task note or a link, that is where the audience and the deadline are.

Ask the user for anything load-bearing that the material does not say: who the readers
are, what they are expected to do with it, and whether there is a house style.

### 2. Compute candidate findings

```bash
python -m erct comms propose <file> \
  --category <column> --value <column, or "2022,2024" for two periods> \
  --filter "<column>=<value>" --unit "%" --decimals 1 \
  --json run/candidates.json
```

Every comparison the table supports, with the arithmetic already correct: highest,
lowest, spread, change between two periods, mixed direction, reordering, clustering,
distance from a named comparator, and which categories report nothing.

Run it more than once, on different slices, when the data has more than one story in
it. The output is deliberately unranked. Interest is not a property of a table.

### 3. Agree the editorial line

This is the step that needs a person. Come back with:

- **The finding**, as one sentence a reader could repeat. Not "inflation fell in most
  economies" but what that means for the reader who has to act on it.
- **Two or three alternatives** you considered and why they are weaker.
- **What the data cannot support.** An outlier that will wreck an axis, a comparison
  between two populations, a mechanism the data does not identify.
- **The products** you recommend, and why those and not others.
- **The shapes.** Which figure for which comparison, and what it will look like.

Then wait. Do not produce until the user has chosen. If they asked for specific
products in natural language ("just the article and the charts", "the full set"),
treat that as settled and do not ask again.

Write the agreed decisions into `PRODUCTION_BRIEF.md` and show it to the user before
running it. The brief is the record of what was decided; the run is mechanical after it.

### 4. Produce

```bash
python -m erct comms run PRODUCTION_BRIEF.md
```

Figures are computed once and written as findings files. Everything else reads them, so
a number that appears in five products was calculated in one place. The prose check
runs before the Word file is written; a sentence the data contradicts stops the build
and names itself.

Products available:

| Product | What it is |
|---|---|
| `article` | the full piece: HTML, Word, print PDF |
| `brief` | two pages: finding, figure, method |
| `infographic` | a designed composition, at one size or several, each re-laid out |
| `story` | one self-contained HTML: scrolling narrative, animated SVG, offline |
| `carousel` | a frame per step of the argument, for a feed |
| `cards` | one image per feed size, carrying the figure |
| `newsletter` | an email edition in HTML and plain text |
| `preview` | the social assets in feed-shaped frames, one file, for sending |
| `slides` | a PPTX someone will edit before the meeting |
| `release` | a data-release portal with maps |
| `page` | the browsable publication index |

Produce a subset with `--only article infographic story`. Put `preview` after the
products it shows: it reads what the run has already made.

**Sending a web product.** Every article and brief also writes `standalone.html`: one
file with every image and chart inlined, which opens from a disk with no network. That
is what you attach to an email. The folder copy keeps its download links; the single
file does not need them. The story and the preview are single files already.

**House style.** `--style wb` anywhere in the command switches the identity colours to
the World Bank house palette (Oxford Blue, Mid Blue, Gold on off-white). The
categorical series are unchanged: that sequence is validated for colour vision
deficiency, and three institutional blues are not separable from one another. Pick one
style for a set and keep it.

### 5. Look at what came out

Open the files. Not the exit code, the files.

```bash
python -m erct comms assemble PRODUCTION_BRIEF.md    # if run separately
```

Then check, in this order:

1. **The figures.** Open each PNG. Is the title the finding or the column name? Is
   anything clipped, overlapping or unreadable at the size it will be seen? Does one
   outlier flatten everything else?
2. **The PDF.** Render the pages to images and look. A PDF that exists is not a PDF
   that is right. Check the page count, check nothing is dark-on-dark, check no figure
   is cut.
3. **The prose.** Read it as a reader. Then re-read for the rules below.
4. **The publication page.** Open `publication/index.html` in a browser and click the
   links.

Report what you actually saw, including anything that did not work.

## Rules that do not bend

These are the ones that make the output publishable rather than plausible.

- **Every number comes from the toolkit.** If a sentence needs a figure that is not in
  the findings, add a figure or cut the sentence.
- **A difference between two percentages is in percentage points**, never percent.
- **Missing is not zero.** Say which categories report nothing, or exclude them and say
  that instead.
- **Describe, do not explain.** Two findings beside each other are not a mechanism. No
  causal verbs unless the study identifies the effect, and then cite it.
- **No significance claims** without standard errors in the data.
- **Attribution on every figure**: publisher, series, year, and the date you read it.
- **Do not reproduce a third party's text or figures.** Quote the numbers, draw them
  yourself, link to the original. Check the licence before reusing anything.
- **The checker is a floor, not a ceiling.** It confirms a number exists somewhere in
  the findings as a value or a difference. It cannot know which pair of values a
  sentence meant, so a wrong number that happens to equal some other difference will
  pass. Read the sentences yourself.
- **Internal process is not reader-facing.** "We verified", "the analysis pipeline",
  "after cleaning the data" belong in the method note, not the article.

## Writing

The target is a professional economic research publication: a World Bank Data Blog
post, an Enterprise Surveys note, an IMF working-paper summary. Read
`reference/editorial-standards.md` before writing the article. The short version:

A headline states the finding, not the topic. A standfirst says what was measured, on
whom, and what changed. Paragraphs carry one idea and run as prose, not as bullet
fragments. The qualification that changes how a reader acts goes in; the one that only
defends you against an imagined objection comes out.

Avoid the register that gives AI copy away: strings of three, "it's not just X, it's
Y", "in today's landscape", adjectives doing the work of evidence, and a closing
paragraph that restates the opening. The checker flags some of these; most of them are
your job.

## Visual choices

Read `reference/visual-design.md` before composing anything. The short version: decide
the composition before the chart, use one accent per page, let the grid be asymmetric,
and reorganise for each channel rather than rescaling one image.

Pick the shape from the comparison, not from habit, and vary it across a publication.

| The comparison | The shape |
|---|---|
| a ranking | `barh` |
| change between two periods | `dumbbell`, or `slope` when the crossings matter |
| a measure with no meaningful zero | `dot` |
| a series over three or more periods | `line` |
| a matrix | `heatmap` |
| more than four series | `small_multiples` |
| which places are in or out | the release map |
| a count with no exceptions | a unit grid: one mark per observation |
| one number that is the whole story | a `stat` block at display size |

A dumbbell can carry a comparison value behind each row with `--reference` and
`--reference-value`, which lets the figure make the point instead of the caption.

Light and dark are both available for social assets. Neither is the default. Choose by
content and audience: dark for a feed, light for anything that will also be printed or
read beside the article.

## Reference

- `reference/production-brief.md` — the brief's full schema, with a worked example
- `reference/editorial-standards.md` — what the English has to clear
- `reference/commands.md` — every command, and the single-step ones underneath

- `reference/visual-design.md` — composition, colour, type, and what to avoid

The single-step commands (`erct chart`, `erct report`, `erct cards`, `erct animate`,
`erct release`, `erct lint`) keep working on their own, with no model involved. Use
them when the user wants one thing rather than a publication.

## Where the time goes

A full run of nine products on five figures takes about a minute of machine time. The
hour before it is reading the material and agreeing the line, and that is the right
split. If a deadline is short, cut products, not step 3.

Rough costs on a laptop: figures a second each, article and brief about four seconds
each with their PDFs and single-file copies, infographic about six, carousel about
four, story about twenty with its stills, newsletter, slides and preview under a
second. `video` is the slow one at thirty seconds or more; leave it out unless someone
asked for it.

Under a hard deadline, cut products, not step 3. A wrong finding produced in nine
formats is nine things to retract.
