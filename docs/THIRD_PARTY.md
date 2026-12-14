# Third-party code, data and assets

What this project depends on, what it deliberately does not reuse, and why.

## Runtime dependencies

| Package | Licence | Used for |
|---|---|---|
| pandas | BSD 3-Clause | reading workbooks, grouping, weighted aggregation |
| numpy | BSD 3-Clause | numeric support under pandas and matplotlib |
| openpyxl | MIT | `.xlsx` |
| matplotlib | PSF-based, matplotlib licence | static PNG and SVG figures |
| Jinja2 | BSD 3-Clause | HTML templating |
| python-docx | MIT | Word output |
| Pillow | MIT-CMU | GIF assembly, contact sheets |
| python-pptx | MIT | slide deck output |
| PyYAML | MIT | the production brief's front matter |
| playwright (optional) | Apache 2.0 | PDF printing, social cards, compositions, rendering checks |
| pypdfium2 (optional) | BSD 3-Clause / Apache 2.0 | rasterising printed pages for inspection |
| xlrd (optional) | BSD 3-Clause | legacy `.xls` |

FFmpeg is called as an external program when it is on `PATH`, and is not bundled or
redistributed. Without it the GIF is still produced and the missing MP4 is reported.

## Fonts

No font file is bundled. The stylesheets name Open Sans first and fall back to the
system sans; the static renderer checks which families are actually installed and uses
the first one it finds, so a missing webfont produces a different face, never a crash
or a warning per label.

## A plotting library this project does not use

A chart skill package, `pro_chart` v1.0.0 by "WorkBuddy", was supplied as a possible
starting point. It was read, not adopted. The audit:

- **No licence.** The archive contains no `LICENSE`, `COPYING` or licence statement in
  `SKILL.md`, `requirements.txt` or the module docstrings. Without a grant of rights
  the source cannot be copied into a public repository or redistributed.
- **A statistical default that is wrong for survey estimates.** `charts/basic.py`
  passes `errorbar='sd'` to Seaborn's bar rendering in four places, so every bar gets a
  standard-deviation whisker whether or not the underlying data supports one. Published
  survey aggregates have no such dispersion to draw.
- **A random fallback presented as a result.** `charts/ml.py` falls back to
  `np.random.dirichlet(...)` for feature importances when SHAP is unavailable, which
  produces a plausible-looking chart from random numbers.
- **Weight the project does not need.** scikit-learn, SHAP, lifelines, pygam and pwlf
  are pulled in for machine-learning and survival plots that have no place in a
  firm-level survey comparison.

Conclusion: the required renderers were written independently in `erct/charts/`. Where
a chart form is conventional, the form is conventional; no code was taken.

## House style preset

`erct/palette.py` carries a `wb` style whose identity colours are the World Bank / DIME
house palette as published in the author's own
[wb-dataviz-toolkit](https://github.com/hildahanyuwang/wb-dataviz-toolkit) (MIT, same
author): Oxford Blue `#002244`, Mid Blue `#006C99`, Electric Blue `#009FDA`, Gold
`#FDB714`, surface `#F7F9FA`, source grey `#5A5A5A`. The hex values are reused; no code
is. The categorical series are deliberately not switched, because that sequence is
validated for colour vision deficiency and three institutional blues are not separable
from one another.

"World Bank", "DIME" and "DECDI" are marks of The World Bank Group. Using the colours
of a public house style is not a claim of affiliation, and nothing here carries a logo
or any institutional branding.

## Design reference

A prototype publication layout, `github.com/hildahanyuwang/open-survey-compass`, was
cloned into a local reference directory outside this repository. It was read for
editorial structure and design tokens. Nothing from it is vendored here: this project is
plain Python, Jinja and vanilla JavaScript, with its own tokens in `erct/palette.py`.
Generator branding, default favicons and template marketing copy from that prototype are
not present, and none of it is reproduced.

Two public research publications were measured in a browser to calibrate typography.
`docs/VISUAL_SPEC.md` records the measurements and marks what could not be measured. No
markup, stylesheet, font or image from either page is reproduced, and the screenshots
taken during measurement are not committed.

## Basemap

`assets/geo/ne_110m_admin_0_countries.zip` is Natural Earth 110m admin 0 countries,
version 5.1.1, downloaded from naciscdn.org on 12 December 2026.
SHA-256 `0f243aeac8ac6cf26f0417285b0bd33ac47f1b5bdb719fd3e0df37d03ea37110`.

Natural Earth is public domain: https://www.naturalearthdata.com/about/terms-of-use/

Every map carries the attribution and this disclaimer, which is this project's own
statement and not anyone else's:

> Made with Natural Earth. Boundaries and names are shown for illustrative purposes and
> do not imply any position on legal status or territorial claims.

`assets/geo/locator_points.json` holds representative points for economies that have no
polygon at 110m, derived from Natural Earth 50m admin 0 countries
(SHA-256 `5fed433373581fa648920435f937d95f2d3c0200e067409c6478dcdf1b853139`). Only the
points needed are stored; the 50m archive itself is not redistributed.

Two code columns are kept because Natural Earth's own `ADM0_A3` and the ISO code differ
for eight territories. Matching on one alone silently drops an economy from a map.

## Data

Two datasets are committed, both public, both quoted as facts with attribution. Neither
reproduces anyone's text, figure or photograph.

**`examples/prices/data/`** — World Bank, World Development Indicators:
`FP.CPI.TOTL.ZG` (inflation, consumer prices, annual percent) and `FP.CPI.TOTL`
(consumer price index, 2010 = 100), for every economy, 2019 to 2024. Retrieved through
the public API on 13 December 2026. Licensed
[CC BY 4.0](https://datacatalog.worldbank.org/public-licenses), which permits
redistribution and adaptation with attribution.

`fetch_wdi.py` performs the retrieval and writes `provenance.json` beside the data: the
exact API calls, each indicator's own definition and compiling organisation, the
database's last-updated stamp and the time of retrieval. `prepare.py` counts how many
economies each statement is true of, and nothing else. One column is derived: the
published index, which is on a 2010 base, is divided by its own 2021 value to rebase it.
That is a division, recorded in `provenance.json`, with the published index kept in the
same file so the arithmetic can be checked.

**`examples/cases/`** — a small worked case quoting published Enterprise Survey
estimates for Liberia in 2017 and 2025, as reported in a World Bank Data Blog article by
Jones Arkoh Paintsil, Yew Chong Soh and Rose Mungai, 12 May 2026. Only the numbers the
article states in its running text are used. The article's own text and figures are not
reproduced; the charts here are drawn from those values by this project, and the article
is cited and linked.

**`assets/releases/wbes_2026_12_formal_panel.json`** records a real, public data release
notice: a title, a month, a survey type, 22 economy names with ISO3 codes, a source URL
and an access date, verified against the live page on that date. It contains no survey
estimates.

The remaining fixtures under `examples/` are synthetic, generated by this project for
testing.

No survey microdata, no confidential record and no private material is present in this
repository or in its history.

## Development

This project was written with AI assistance (Claude Code), directed, reviewed and
corrected by the author. Commits are authored under the author's own Git identity. The
test suite and the recorded outputs are what the claims in the README rest on.
