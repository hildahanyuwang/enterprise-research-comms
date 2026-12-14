# Composition

A chart answers a question. A composition decides which question the reader meets
first, how much of the page that answer is worth, and what sits next to it. Most of
the design work is the second thing, and almost none of it is choosing a chart type.

The reference points are the Enterprise Surveys and World Bank Data Blog house style for
restraint and attribution, and the FT, Reuters Graphics, Bloomberg Graphics, The Pudding
and Our World in Data for how a finding is staged. What they have in common: one idea
per view, direct labels instead of legends wherever possible, type doing the ranking,
and no ornament that is not data.

## Decide the composition before the chart

Write the finding as one sentence. Then ask what the reader has to see to believe it.

- **A count with no exceptions** — "174 of 174" — wants a unit grid. A reader can count
  the marks. A bar of length 174 asserts; a grid with no empty square demonstrates.
- **A ranking** — wants bars, sorted, with the values set directly at the end of each.
- **A change between two moments** — wants a dumbbell for the size of the move, or a
  slope when what matters is who overtook whom.
- **A single number that is the whole story** — wants to be set at display size with
  nothing competing, and the qualification directly underneath.
- **A contrast between two readings of the same data** — wants two panels on one page,
  the same economies in the same order, so the reader does the comparison.
- **A path over time** — wants a line, or small multiples past four series.

## The grid

Compositions are twelve columns. A block declares its span.

```yaml
- { kind: units, span: 7, ... }
- { kind: stat,  span: 5, ... }
```

Asymmetry is the point. A 7–5 split reads as a main statement and its consequence; a
6–6 split reads as a comparison; a full 12 reads as a new section. Varying the split
down the page is most of what makes a page look composed rather than stacked.

## Blocks

| Block | Carries |
|---|---|
| `title` | kicker, headline, standfirst, on a band |
| `stat` | one number at display size with its label and qualifier |
| `units` | a dot matrix or waffle: one mark per observation |
| `bars` | a bar strip drawn in markup, directly labelled |
| `compare` | two or three values side by side |
| `change` | a from-to pair with the arrow carrying direction |
| `chart` | a rendered figure from a findings file |
| `text` | the turn in the argument, one short paragraph |
| `note` | source, method, limits, set small |
| `rule`, `space` | the breath between sections |

The engine fits the composition to the declared canvas: if the content overflows, type
and spacing step down together until it fits, and the run says by how much. A page that
needs a scale below about 0.7 has too much on it. Remove a block rather than squint.

## Colour

One accent per composition, spent on the single thing the reader must not miss.
Everything else that carries data takes the brand colour; everything that is context
takes grey.

The common failure is an accent doing three jobs at once: the hero number, the unit
grid and a highlighted bar all in red. The reader then has no way to know which red
means "look here". Pick one.

Dark is a choice, not a default. Dark for a feed, light for anything that will also be
printed or read beside the article.

## Type

Three sizes do most of the work: the headline, the reading size, and the small size for
source and method. A fourth, the display number, appears once or twice.

Set the headline to the finding. Let the standfirst carry what was measured, on whom,
and over what period. If the headline needs a subtitle to make sense, it is not a
headline yet.

## Whitespace

Space is how a reader knows what belongs together. The useful question is not "is there
enough white space" but "does the spacing group the right things". A hero statement with
air around it and a dense method note at the bottom is correct; even spacing throughout
is not a composition, it is a list.

## Cross-channel

The same finding becomes different products by being **reorganised**, not rescaled.

- The **poster** can carry the full argument: hero, counts, a ranking, method.
- The **square** drops the ranking and leads with the count.
- The **portrait** leads with the single number and one unit grid.
- The **carousel** gives each step of the argument its own frame.
- The **newsletter** leads with one figure and a link.

Write different headlines for them. A headline that fits a 1200×1500 poster is usually
too long for a 1080 square, and the shorter one is often better.

## Interactive stories

Scroll, a column of text, a graphic that stays, and a graphic that reorganises itself
as the reader arrives at each claim. Marks are keyed by category, so a bar that becomes
a dot is the same bar and the reader can follow it.

Motion earns its place only by showing what changed. A chart that animates on load for
decoration costs the reader attention and returns nothing. Sort, filter, highlight and
change-of-view are the four moves worth animating.

Controls are the author's, not a dashboard's. Add a button when a reader will want to
ask one specific follow-up question, and name the question on the button.

## What to avoid

- A dashboard: several unrelated charts on one screen with no argument between them.
- Chart junk: gradients, shadows, 3D, icons that duplicate the label.
- A legend where a direct label would fit.
- A figure whose title names the variable rather than the finding.
- Photographs of people as decoration, and generated imagery of any kind.
- Six colours where two would do.
- An outlier left in to be "complete" that flattens everything else. Take it out, say
  that you did, and give it its own panel.
