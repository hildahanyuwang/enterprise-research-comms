"""Design tokens for two deliberate modes.

**Editorial Light** is the publication mode: reports, blogs, research figures, PDF and
the main publishing site. White paper, dark text, generous measure. It is forced, not
inherited, so a reader's browser or operating system preference cannot turn a figure
unreadable, and print behaves like print.

**Visual Story Dark** is the media mode: social covers, carousel pages, release
posters, motion graphics. Midnight ground, light type, one idea per frame, a large
figure doing the work. It is chosen by the author for an asset that will be seen in a
feed, never triggered by a browser setting.

The two never cross. A dark asset is an export; a publication page is always light.

Typography and spacing follow measurements taken from two public research publications
on 12 December 2026 (see docs/VISUAL_SPEC.md). Colours are this project's own.
"""

# --- Page -------------------------------------------------------------------------
PAGE = "#ffffff"          # the sheet a figure is printed on
PLANE = "#f4f6f8"         # the plane the sheet sits on
TINT = "#e8f2f9"          # quiet fill for callouts and table headers
RULE = "#d1d5d8"
RULE_STRONG = "#aeb4ba"

INK = "#1d2024"           # headings
INK_BODY = "#333333"      # running text, measured from the reference blog
INK_2 = "#4a4f55"         # captions, decks
INK_MUTED = "#6b7076"     # source lines, axis labels
GRID = "#e4e7ea"

BRAND_DEEP = "#0c2d4f"    # navigation band, title band
BRAND_MID = "#15609f"
LINK = "#0b5ea8"
EDITORIAL = "#c0391f"     # one accent, used for a kicker or a highlighted mark

# --- Visual Story Dark -------------------------------------------------------------
MIDNIGHT = "#0B1930"      # the ground for media assets
NAVY = "#0B2E6B"          # panels and bands on midnight
RESEARCH_BLUE = "#2F6FB3"  # the working blue, legible on both grounds
ICE_BLUE = "#B9D6F2"       # secondary type and light marks on midnight
ACCENT = "#E76F51"         # one accent, for a single emphasis per asset
DARK_INK = "#FFFFFF"
DARK_INK_2 = "#D9E6F5"
DARK_MUTED = "#8FA6C4"
DARK_LAND = "#16294A"      # unselected land on a dark map
DARK_RULE = "#1E3A66"
DARK_GRID = "#17304F"

DARK_SERIES = ["#7FB3EA", "#F2A07B", "#63D3A6", "#F3C969",
               "#F1A7C4", "#6FD08C", "#A79BEE", "#F28A89"]


def mode_tokens(mode: str) -> dict:
    """The surface, ink and series for one mode, by name."""
    if mode == "dark":
        return {"page": MIDNIGHT, "panel": NAVY, "ink": DARK_INK, "ink_2": DARK_INK_2,
                "muted": DARK_MUTED, "rule": DARK_RULE, "grid": DARK_GRID,
                "series": DARK_SERIES, "accent": ACCENT, "no_data": DARK_LAND}
    return {"page": PAGE, "panel": TINT, "ink": INK, "ink_2": INK_2,
            "muted": INK_MUTED, "rule": RULE, "grid": GRID, "series": SERIES,
            "accent": EDITORIAL, "no_data": NO_DATA}


# --- Series ------------------------------------------------------------------------
# Eight categorical slots, validated for colour-vision deficiency against a white page.
# Slot order is the safety mechanism: adjacent pairs stay separable. Do not reorder,
# do not generate a ninth; fold the tail into "Other" or use small multiples.
SERIES = [
    "#2a78d6",  # blue
    "#eb6834",  # orange
    "#1baf7a",  # aqua
    "#eda100",  # yellow
    "#e87ba4",  # magenta
    "#008300",  # green
    "#4a3aa7",  # violet
    "#e34948",  # red
]
MUTED_MARK = "#b9bdc2"    # de-emphasised bars, dots and map polygons
ACCENT_MARK = EDITORIAL   # the one mark a figure singles out; swapped in dark mode

# Single-hue ramp for magnitude: choropleths, heatmaps. Light means low, never "missing".
SEQUENTIAL = ["#dbe9fa", "#b7d3f6", "#8ab6ee", "#5a97e4", "#2f78d4", "#1b5bab", "#123f7c"]
# Two poles plus a neutral middle, for differences that have a sign.
DIVERGING = ["#b4510e", "#da8a46", "#efc69a", "#eceae6", "#9fc2e8", "#4b8bd0", "#1b5bab"]
NO_DATA = "#e9ebed"       # a category with no value. Never a step of the ramp.
NO_DATA_HATCH = "///"

# --- Type --------------------------------------------------------------------------
FONT_STACK = ["Open Sans", "Segoe UI", "Arial", "DejaVu Sans"]

# Point sizes for static figures, chosen to stay legible at a 6-inch print width.
TYPE = {
    "figure_title": 12.5,
    "figure_subtitle": 9.8,
    "axis": 9.2,
    "tick": 9.2,
    "value_label": 9.4,
    "footnote": 8.0,
    "legend": 9.2,
}


def series_color(i: int) -> str:
    return SERIES[i % len(SERIES)]


def css_variables(mode: str = "light") -> str:
    """The same tokens for the HTML templates, so a figure and its page agree."""
    if mode == "dark":
        t = mode_tokens("dark")
        rows = [("--page", t["page"]), ("--plane", MIDNIGHT), ("--panel", t["panel"]),
                ("--tint", t["panel"]), ("--rule", t["rule"]),
                ("--rule-strong", "#2B4E85"), ("--ink", t["ink"]),
                ("--ink-body", t["ink_2"]), ("--ink-2", t["ink_2"]),
                ("--ink-muted", t["muted"]), ("--grid", t["grid"]),
                ("--brand-deep", NAVY), ("--brand-mid", RESEARCH_BLUE),
                ("--link", ICE_BLUE), ("--editorial", ACCENT),
                ("--muted-mark", "#35517F"), ("--no-data", DARK_LAND)]
        rows += [(f"--series-{i + 1}", c) for i, c in enumerate(DARK_SERIES)]
        rows += [(f"--seq-{i + 1}", c) for i, c in enumerate(SEQUENTIAL)]
        return "\n".join(f"  {k}: {v};" for k, v in rows)
    rows = [
        ("--page", PAGE), ("--plane", PLANE), ("--tint", TINT),
        ("--rule", RULE), ("--rule-strong", RULE_STRONG),
        ("--ink", INK), ("--ink-body", INK_BODY), ("--ink-2", INK_2),
        ("--ink-muted", INK_MUTED), ("--grid", GRID),
        ("--brand-deep", BRAND_DEEP), ("--brand-mid", BRAND_MID),
        ("--link", LINK), ("--editorial", EDITORIAL),
        ("--muted-mark", MUTED_MARK), ("--no-data", NO_DATA),
    ]
    rows += [(f"--series-{i + 1}", c) for i, c in enumerate(SERIES)]
    rows += [(f"--seq-{i + 1}", c) for i, c in enumerate(SEQUENTIAL)]
    return "\n".join(f"  {k}: {v};" for k, v in rows)

# --- House styles -------------------------------------------------------------------
# A style changes the identity colours: the band, the headings, the single accent, the
# surface. It does not touch SERIES, because that sequence is validated for colour
# vision deficiency and three institutional blues are not separable from one another.
#
# `wb` is the World Bank / DIME house palette as published in the author's own
# wb-dataviz-toolkit (MIT, github.com/hildahanyuwang/wb-dataviz-toolkit): Oxford Blue,
# Mid Blue, Electric Blue, Gold, on an off-white surface with grey source notes.

STYLES = {
    "editorial": {},
    "wb": {
        "BRAND_DEEP": "#002244",     # Oxford Blue: bands, headings
        "BRAND_MID": "#006C99",      # Mid Blue: the data mark
        "BRAND_BRIGHT": "#009FDA",   # Electric Blue: the highlight
        "LINK": "#006C99",
        "EDITORIAL": "#FDB714",      # Gold, used once per page and never for text
        "PLANE": "#F7F9FA",
        "INK": "#002244",
        "INK_MUTED": "#5A5A5A",
        "TINT": "#E6F4FB",
    },
}
_ACTIVE = "editorial"


def use(style: str) -> str:
    """Switch the identity colours for this process. Returns the style now in force."""
    global _ACTIVE
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; have {', '.join(sorted(STYLES))}")
    for name, value in STYLES["editorial"].items():      # nothing to restore from
        globals()[name] = value
    if style != "editorial":
        for name, value in _BASE.items():
            globals()[name] = value
        for name, value in STYLES[style].items():
            globals()[name] = value
    else:
        for name, value in _BASE.items():
            globals()[name] = value
    _ACTIVE = style
    return _ACTIVE


def active() -> str:
    return _ACTIVE


# The shipped values, kept so a style can be switched off again in the same process.
_BASE = {name: globals()[name] for name in
         ("BRAND_DEEP", "BRAND_MID", "LINK", "EDITORIAL", "PLANE", "INK", "INK_MUTED",
          "TINT") if name in globals()}
_BASE.setdefault("BRAND_BRIGHT", globals().get("BRAND_MID"))
BRAND_BRIGHT = _BASE["BRAND_BRIGHT"]
