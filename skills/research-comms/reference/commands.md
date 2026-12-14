# Commands

Two layers. The workflow commands run the whole path. The single-step commands under
them do one thing each and need no model; they are what the workflow calls.

## Workflow

```bash
python -m erct comms inspect  <folder> [--json run/materials.json]
python -m erct comms propose  <file> --category C --value V [--filter "A=B"] \
                              [--series S] [--unit "%"] [--decimals 1] \
                              [--benchmark CATEGORY] [--json run/candidates.json]
python -m erct comms template [--out PRODUCTION_BRIEF.md]
python -m erct comms check    <brief.md>
python -m erct comms produce  <brief.md> [--out run] [--only article cards] [--force]
python -m erct comms assemble <brief.md> [--run run] [--out publication]
python -m erct comms run      <brief.md> [--out run] [--only ...] [--force]

python -m erct --style wb comms run <brief.md>   # World Bank house colours
```

`run` is produce then assemble. `--force` builds the documents even when the checker
says the text contradicts the data; use it only after reading what it flagged.

### Sending the result

```bash
# written automatically beside every article and brief
run/products/article/standalone.html     # one file, everything inlined, opens offline
run/products/brief/standalone.html
run/products/story/<id>.html             # one file already
run/products/preview/<id>_preview.html   # the social assets in feed frames
```

A publication folder is the right shape to work in and the wrong shape to email. The
single-file copies carry every image and chart inside them; the folder copies keep the
download links. Check one before sending it: open it from a different directory, with
the network off.

### What a run leaves behind

```
run/
  figures/<id>/     chart.png, chart.svg, calculations.csv, findings.json
  products/<type>/  the product's own files
  manifest.json     every step, whether it succeeded, how long it took
publication/
  index.html        the browsable page
  figures/          figures with their data
  documents/        PDF, Word, HTML, plain text
  assets/           cards, carousel frames, video
  manifest.json, README.md
```

The run folder is the record of how things were made. The publication folder is what
you hand to someone.

## Single step

These work on their own, with no brief and no model.

```bash
# One figure from one slice of a workbook
python -m erct chart DATA.xlsx --sheet Indicators --header-row 4 \
  --filter "Year=2025" --category Economy --value Value \
  --chart barh --unit "%" --decimals 1 --sort desc --id loans \
  --title "<the finding>" --subtitle "<population, unit, period>" \
  --source "<publisher, series, year>" --access-date 2026-12-13 \
  --note "<what a reader could otherwise take from it that is not true>" \
  --out out/loans

# Check prose against the findings
python -m erct lint --brief article.md --findings out/loans/findings.json

# Publication: HTML, Word, optional PDF
python -m erct report --brief article.md --findings out/loans/findings.json \
  --layout editorial --out out/report --pdf

# Social cards
python -m erct cards out/loans/findings.json --sizes link square portrait \
  --kicker "..." --stat "7.9%" --stat-label "..." --cta "..." --out out/cards

# Animated figure
python -m erct animate out/loans/findings.json --motion reveal --out out/video

# Data release portal, with maps
python -m erct release record.json --out out/release

# The local workbench
python -m erct studio --project .
```

## Chart types

| Type | Use it for |
|---|---|
| `barh` | a ranking |
| `bar` | a ranking with few, short category names |
| `dot` | a measure with no meaningful zero |
| `lollipop` | a ranking where the bar's area would mislead |
| `dumbbell` | change between two periods, size of change |
| `slope` | change between two periods, crossings |
| `line` | three or more periods |
| `heatmap` | a matrix |
| `small_multiples` | more than four series |

Maps come from `erct release` and need a record in the `erct-release/1` schema.

## Flags worth knowing

| Flag | Why |
|---|---|
| `--header-row N` | the column names are not on row 1 |
| `--filter "COL=A\|B"` | keep two values of a column |
| `--mode micro --weight COL` | microdata, with the weight the documentation specifies |
| `--missing -9 -99` | exclude codes that are answers, not numbers |
| `--benchmark CATEGORY` | add a comparison column to the calculations |
| `--highlight CATEGORY` | single out one category: bar and dot mute the rest, dumbbell bands the row and marks it in the accent |
| `--total N` | counts out of a shared denominator, drawn as a track behind each bar |
| `--reference`, `--reference-value` | a comparison mark behind each dumbbell row |
| `--scale 100` | the source stores shares as 0 to 1 |

## When something fails

The commands stop rather than guess, and say what they needed.

- *contains [-9, -99]* — missing codes. Check the codebook, then `--missing` or
  `--keep-codes`.
- *rows repeat the same combination of ...* — the sheet is long format. Filter to one
  row per category, or pass `--series`.
- *the column names look like they are on row 4* — pass `--header-row 4`.
- *a dumbbell needs exactly two series* — the value column resolved to one or three.
- *contradicted by the data* — the sentence is wrong, or the figure is. Read both
  before reaching for `--force`.
