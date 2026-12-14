# Enterprise Research Communications Toolkit

Research material in, finished publication out.

Communicating research means producing one finding in six shapes for six audiences, and
the usual failure is that the shapes drift apart. A number gets retyped into a slide, a
figure is rebuilt for a newsletter, and by the time anyone notices, three versions of
one statistic are in public.

This package computes each figure once and writes it to a findings file. Every product
reads that file: the article, the brief, the infographic, the interactive story, the
carousel, the cards, the newsletter, the deck. A number that appears in five places was
calculated in one, and if the data changes they all change together or none of them do.

Before the Word file is written, the prose is checked back against the data.
Superlatives, rankings, ranges, directions, differences in percentage points and claims
that tie two indicators together are read out of the text and evaluated against the
findings. A sentence the data contradicts stops the build and names itself.

**See it:** <https://hildahanyuwang.github.io/enterprise-research-comms/> — a worked
example produced by one command, with the interactive story, the PDFs and the assets
all openable.

## Install

```bash
pip install -e ".[render]"
python -m playwright install chromium     # PDFs, social cards, compositions
```

Python 3.10 or later. Without the `render` extra the HTML, Word, CSV and SVG outputs
still build and the commands say which ones were skipped.

## Run the worked example

```bash
cd examples/prices
python -m erct comms run PRODUCTION_BRIEF.md
```

About forty-five seconds for five figures and nine products. The data files it reads
are committed, so it runs without a network; `python data/fetch_wdi.py` refreshes them
from the World Bank API.

It writes two folders. `run/` records how each file was made: a folder per figure with
its PNG, SVG, calculations and findings file, a folder per product, and a manifest of
every step with its result and its duration. `publication/` is the flat tree you hand
to someone, with an index page that opens each piece.

## The workflow

```bash
python -m erct comms inspect  <folder>      # what is in the material, and what will break
python -m erct comms propose  <file> --category C --value V
python -m erct comms template               # write a PRODUCTION_BRIEF.md to fill in
python -m erct comms check    PRODUCTION_BRIEF.md
python -m erct comms run      PRODUCTION_BRIEF.md
```

`inspect` reports every file, its structure, its numeric and grouping columns, and the
problems that would otherwise produce a wrong figure quietly: a header that is not on
row 1, values stored as text because of a percent sign, a long-format sheet, mixed
survey years, missing codes, negative values.

`propose` computes every comparison a table supports and attaches the numbers that make
each one true: highest, lowest, spread, change between two periods, mixed direction,
reordering, clustering, distance from a named comparator, and which categories report
nothing. It does not rank them. Interest is not a property of a table.

The **production brief** is one file: editorial decisions in YAML front matter, the
article in the body, figures and products declared alongside. A brief written by you, a
colleague or a model is the same file, which is why nothing in it is a path to an
intermediate file or a command flag.

## Products

| Product | What it is |
|---|---|
| `article` | the full piece: HTML with openable evidence, Word, print PDF |
| `brief` | two pages: the finding, the figure, the method |
| `infographic` | a designed composition, laid out again for each size rather than rescaled |
| `story` | one self-contained HTML: scrolling narrative, animated SVG, offline |
| `carousel` | a frame per step of the argument |
| `cards` | one image per feed size, each carrying the figure |
| `newsletter` | an email edition in HTML and plain text |
| `slides` | a PPTX someone will edit before the meeting |
| `release` | a data-release portal with maps |
| `page` | the browsable publication index |

## Single-step commands

Each works on its own, with no workflow and no model.

```bash
python -m erct chart DATA.xlsx --sheet Indicators --header-row 4 \
  --filter "Year=2025" --category Economy --value Value \
  --chart barh --unit "%" --sort desc --id loans \
  --title "<the finding>" --source "<publisher, series, year>" \
  --access-date 2026-12-13 --out out/loans

python -m erct lint   --brief article.md --findings out/loans/findings.json
python -m erct report --brief article.md --findings out/loans/findings.json --pdf
python -m erct cards  out/loans/findings.json --sizes link square portrait
python -m erct release record.json
```

Nine chart forms: `barh`, `bar`, `dot`, `lollipop`, `dumbbell`, `slope`, `line`,
`heatmap`, `small_multiples`. Pick from the comparison, not from habit: a ranking is a
bar, a change between two periods is a dumbbell or a slope, a count with no exceptions
is a unit grid.

## With Claude Code

```bash
python skills/install.py
```

Start Claude Code in a folder holding research material and ask for what you need in
plain language. The skill reads the material, brings back candidate findings with their
evidence, agrees an editorial line with you, and then calls the commands above. It does
not compute values, draw charts or write HTML: those stay in tested code.

`skills/research-comms/reference/` holds the brief schema, the editorial standards the
English is held to, the command reference, and a note on composition.

## What it will not do

- Decide what the story is.
- Recompute a number after the analysis step. Every renderer reads `findings.json`.
- Fill a gap with an estimate. Missing is reported as missing, never as zero.
- Claim significance without standard errors in the data.
- Average a missing-value code. It stops and tells you which codes it found.
- Send anything anywhere. No account, no key, no external request at runtime.

## Tests

```bash
python examples/run_demo.py          # the fixtures the tests read
python tests/render_gallery.py       # 9 chart forms
python tests/test_comms.py           # the workflow end to end
python tests/test_linter.py          # the prose checker
python tests/test_casebook.py        # cases it must keep catching
python tests/test_print.py           # the printed page is light and paginates
python tests/test_release.py         # the release case and its maps
```

## Sources and licences

This package is MIT. The example data is World Bank World Development Indicators
(FP.CPI.TOTL.ZG, FP.CPI.TOTL) under CC BY 4.0, retrieved through the public API; the
retrieval script, the API calls and the access date are committed beside it. Maps use
the Natural Earth 1:110m basemap, public domain. No font is bundled. No third-party
text, figure or photograph is reproduced anywhere in this repository: published
statistics are quoted as facts with attribution, and every chart is drawn here from
those values. The full audit is in [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md).

An independent open-source project by Hanyu Wang. Not affiliated with, endorsed by, or
a publication of the World Bank Group or any other institution named as a data source.
