# The production brief

One file says what to make and from what. It carries the editorial decisions, the
article text, and the figure definitions. It carries no paths to intermediate files, no
order of operations and no command flags beyond the ones that describe a figure.

A brief written by you, by the user, by a colleague or by another model is the same
file. That is the point: the editorial decisions survive the conversation they were
made in.

    python -m erct comms template --out PRODUCTION_BRIEF.md   # a skeleton to fill in
    python -m erct comms check PRODUCTION_BRIEF.md            # valid? what will it make?
    python -m erct comms run   PRODUCTION_BRIEF.md            # produce, then assemble

## Shape

YAML front matter, then the article in Markdown.

The front matter has three kinds of field. **Editorial** fields are what prints:
title, standfirst, byline, date. **Production** fields say what to compute and what to
make: `dataset`, `figures`, `products`. **Provenance** fields are inherited by every
figure that does not override them: `source`, `access_date`.

## Editorial fields

| Field | What it is |
|---|---|
| `title` | the finding as a sentence, not the topic |
| `standfirst` | what was measured, on whom, and what changed. Two or three lines |
| `kicker` | the kind of piece: Research note, Data story, Policy brief |
| `byline`, `byline_role` | who is accountable for it |
| `date` | as it prints, e.g. `13 December 2026` |
| `contact` | a site or address a reader can reply to |
| `layout` | `editorial` for an article, `brief` for the two-page format |
| `language` | `en` or `es` |
| `tags` | comma separated |
| `methodology` | how the estimates were produced, in a reader's words |
| `limitations` | what the data cannot answer |
| `headline_value`, `headline_label`, `headline_note` | the brief layout's hero number |

`headline_*` only appear in the `brief` layout. In `editorial` they are ignored.

## Production fields

```yaml
dataset:
  file: data/prices.csv      # relative to this brief
  sheet: Indicators          # workbooks only
  header_row: 1              # the row holding column names

figures:
  - id: rates
    chart: dumbbell
    category: economy
    value: "inflation_2022,inflation_2024"
    filter: ["g20=yes"]
    unit: "%"
    decimals: 1
    sort: none
    title: Inflation fell in seventeen of the nineteen G20 economies
    subtitle: Annual consumer price inflation, percent
    note:
      - Argentina is plotted but its 2024 value sits far outside the rest.
    reference: Target, 2 percent
    reference_value:
      United States: 2.0

products:
  - type: article
    figures: [rates, level]
  - type: brief
    figures: [rates]
    body_file: brief-text.md
  - type: cards
    figure: rates
    sizes: [link, square, portrait]
    kicker: Prices
    stat: "17 of 19"
    stat_label: G20 economies where inflation fell between 2022 and 2024
    cta: Read the note
  - type: carousel
    file: carousel.json
    mode: light
    size: portrait
  - type: newsletter
    file: newsletter.json
  - type: video
    figure: rates
    motion: reveal
  - type: page
```

### Figure fields

`id`, `category` and `value` are required. Everything else has a default.

| Field | Notes |
|---|---|
| `chart` | `barh` `bar` `dot` `lollipop` `dumbbell` `slope` `line` `heatmap` `small_multiples` |
| `value` | one column, or two comma-separated for a before and after |
| `series` | the column that splits a long sheet into series |
| `filter` | a list; supports `=` `!=` `>=` `<=` `>` `<` and `COL=A\|B` |
| `sort` | `desc` `asc` `category` `none` |
| `highlight` | one category drawn in colour, the rest muted |
| `benchmark` | a category every other is measured against |
| `reference`, `reference_value` | a comparison mark behind each dumbbell row |
| `note` | a list; each becomes a footnote under the figure |
| `limitation` | a list; each goes into the method box, not under the figure |
| `source`, `access_date` | override the brief's |
| `file`, `sheet`, `header_row` | override the brief's dataset for this figure |
| `unit`, `decimals`, `width`, `height`, `dpi`, `scale` | as in `erct chart` |

A figure with no `title` falls back to the column name, which is never a finding.
`check` warns about it.

### Product fields

| Type | Needs |
|---|---|
| `article` | `figures`, and text in this brief's body or in `body_file` |
| `brief` | the same; renders the two-page layout |
| `cards` | `figure`; optionally `sizes`, `kicker`, `title`, `stat`, `stat_label`, `cta` |
| `carousel` | `file` pointing at a carousel spec; optionally `mode`, `size` |
| `newsletter` | `file` pointing at a newsletter issue |
| `video` | `figure`; optionally `motion`, `frames`, `hold`, `fps` |
| `release` | `file` pointing at an `erct-release/1` record |
| `page` | nothing; builds the browsable publication index |

In a carousel or newsletter spec, a block may name a figure by its `id`:

```json
{ "type": "chart", "text": "...", "findings": "rates" }
```

The chart is then drawn for that asset, in that asset's mode, without a second title.

## The body

Markdown. Two things are special.

**Figure placement.** `[figure:rates]` puts the figure there. A figure that is defined
and never placed still renders and still appears in the publication folder; it just
does not appear in the article.

**Claims.** Wrap a load-bearing sentence in double braces to attach its evidence:

```
{{drop: Inflation fell in seventeen of the nineteen G20 economies between 2022 and 2024.}}
```

The checker reads it back against the findings. If the data contradicts it, the Word
file is not written and the sentence is named. The identifier before the colon is
optional and only used in the report.

## What validation catches, and what it does not

`check` catches: invalid YAML, a figure with no id or no data file, a file that does
not exist, two figures sharing an id, a product asking for a figure that is not
defined, an unknown product type, text products with no text.

`check` does not open the data. A column name that is not in the CSV surfaces at
`produce`, with the available columns listed.
