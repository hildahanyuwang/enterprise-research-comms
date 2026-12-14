# Visual specification

What the publication templates are calibrated against, what was measured, and what was
not. Measurements are facts about rendered pages, taken to calibrate an independent
design. No official stylesheet, font file, image or markup is copied or redistributed
here, and the screenshots taken during measurement are kept out of this repository.

## How the measurements were taken

12 December 2026, Chromium through Playwright, desktop viewport 1440 x 1000 and mobile
viewport 390 x 844, computed styles read from the live pages. The script is
`tests/measure_reference.py`. Values below are what the browser reported.

### Reference A, a research blog post

`blogs.worldbank.org/en/opendata/liberia-s-private-sector-in-focus--what-the-data-reveal`

| Property | Measured |
|---|---|
| Body font | Open Sans |
| Body text | 18 px, line height 29 px (1.61), colour `rgb(51,51,51)` |
| Running text column | 840 px at a 1440 px viewport; 360 px at 390 px |
| Headline | 40 px, line height 48 px, weight 500, face Andes, colour `rgb(51,51,51)` |
| Headline column | 950 px |
| Section heading | 32 px, line height 40 px, weight 600 |
| Page header height | 87 px |
| Page background | white |

### Reference B, a methodology portal page

`www.enterprisesurveys.org/en/methodology`

| Property | Measured |
|---|---|
| Body font | Open Sans |
| Body text | 16 px, line height 28 px (1.75), colour `rgba(0,0,0,0.87)` |
| Page heading | 40 px, line height 46 px, weight 700, white on a coloured band |
| Section heading | 32 px, line height 40 px, weight 600 |
| Link colour | `rgb(0,113,188)` |
| Nav element height | 35 px |
| Page background | white |

### Not verified

- The running-text column width on Reference B. The widest qualifying paragraph
  measured 1280 px, which is a container rather than a text column; the real measure
  was not isolated.
- The mobile paragraph width on Reference B. The probe returned 0, so nothing was
  recorded.
- Vertical rhythm, margins between sections, and figure caption styles on both pages.
  No `figcaption` element was present to measure; captions are images.
- Font files. Both pages load webfonts that are not redistributed with this project.

## What this project does with that

The intent is a familiar professional research-publication reading experience, not a
copy of either site. The decisions below are this project's own.

| Decision | Value | Why |
|---|---|---|
| Body text | 18 px, line height 1.61 | matches the measured research-blog reading setting |
| Running text column | 36 rem, about 648 px | close to the measured 840 px once the page is narrower overall; a shorter measure for a document that is also printed |
| Figure column | 46 rem | figures break out of the text column, which neither reference does, because the charts here carry their own labels |
| Headline | clamp(1.9rem, 1.2rem + 2.6vw, 2.5rem), weight 600 | the measured 40 px at the top end, in the project's own sans |
| Section heading | 1.44 rem, weight 600 | smaller than the measured 32 px; at this column width 32 px overpowers the text |
| Type face | Open Sans where installed, then Segoe UI, system sans | Open Sans is named because it is what research publishing uses; it is not bundled |
| Colour scheme | light only | see below |
| Accent | navy `#0c2d4f`, mid blue `#15609f` | this project's own tokens, not sampled from either page |

### Two modes, which never cross

**Editorial Light** is the publication mode: reports, blogs, research figures, the PDF,
the portal and the submission site. White paper, dark type.

**Visual Story Dark** is the media mode: social covers, carousel pages, release posters
and motion frames. Midnight ground (`#0B1930`), navy panels (`#0B2E6B`), research blue
(`#2F6FB3`), ice blue type (`#B9D6F2`), one accent (`#E76F51`) used once per asset.

A dark asset is an export the author chose. It is never a theme a browser turned on, and
no publication page has a dark variant. The two palettes live in `erct/palette.py` and
are reachable as `mode_tokens("light"|"dark")` and `css_variables(mode)`.

Component composition, not a template to pour text into: cover, lead finding, big
number, comparison, bars, chart, geographic release, context, method and source,
closing. Sizes 1080x1350, 1080x1080, 1200x627 and 1920x1080. Theme, scale, spacing,
alignment, accent and chart placement are parameters of the page spec, and the spec is
written next to the rendered asset so it can be edited and re-rendered.

### One light scheme for publications

Publications here are printed, emailed, projected and screenshotted. A dark variant
doubles the ways a figure can arrive unreadable, so there is none: `color-scheme: light`
is declared, every surface and text colour is set explicitly, and the print stylesheet
restates them. `tests/test_print.py` renders the PDF twice, once with the browser
preferring light and once preferring dark, and fails if the two differ or if any page
is not a light page with dark marks on it.

### Deliberately not borrowed

No logo, wordmark, seal or official colour. No gradient title bands, glass panels,
decorative icons, oversized marketing headings or animated page furniture. The masthead
names this toolkit and the footer states that the publication is independent.
