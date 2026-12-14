"""Maps, drawn from a vendored public-domain basemap, with every economy accounted for.

A map of a data release is easy to get wrong in ways that look fine. An economy absent
from the release gets shaded like an economy with no data at all. A small island state
falls off a low-resolution basemap and nobody notices. A count of datasets gets read as
a measure of how well a region is covered.

So this module keeps three rules:

* Not in this release is not the same as no data. The legend says which it is.
* Every economy in the input is represented. Anything with no polygon at the working
  resolution gets a locator point, and anything that cannot be matched at all is
  reported rather than dropped.
* A release map is binary. It shows membership, not intensity, because a count of
  datasets is not a measure of coverage.

Basemap: Natural Earth 110m admin 0 countries, public domain, vendored in assets/geo
with its version and checksum. Boundaries and names are shown for illustrative purposes
and do not imply any position on legal status or territorial claims.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .. import palette as P
from . import static

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "geo"
BASEMAP = ASSETS / "ne_110m_admin_0_countries.zip"
LOCATORS = ASSETS / "locator_points.json"

ATTRIBUTION = ("Made with Natural Earth. Boundaries and names are shown for "
               "illustrative purposes and do not imply any position on legal status "
               "or territorial claims.")

# Regions worth framing on their own, in degrees: (west, south, east, north)
REGIONS = {
    "world": (-180, -58, 180, 84),
    "africa": (-20, -36, 54, 38),
    "west_africa": (-20, 2, 16, 28),
    "latin_america": (-95, -56, -32, 33),
    "europe": (-12, 34, 32, 62),
    "middle_east": (24, 11, 64, 42),
    "east_asia_pacific": (92, -25, 180, 30),
}


def load_basemap():
    import geopandas as gpd
    if not BASEMAP.exists():
        raise FileNotFoundError(
            f"{BASEMAP} is missing. Run tools/fetch_basemap.py to vendor it.")
    gdf = gpd.read_file(f"zip://{BASEMAP}")
    gdf["code"] = gdf["ADM0_A3"]
    return gdf


def load_locators() -> dict:
    if not LOCATORS.exists():
        return {}
    return json.loads(LOCATORS.read_text(encoding="utf-8")).get("points", {})


def match(codes, basemap=None):
    """Split the requested codes into polygons, locator points and unmatched.

    Returns (matched_codes, locator_codes, unmatched_codes). Nothing is silently lost:
    whatever cannot be drawn is handed back so the caller can report it.
    """
    gdf = load_basemap() if basemap is None else basemap
    have = set(gdf["code"]) | set(gdf["ISO_A3"])
    locators = load_locators()
    matched, located, unmatched = [], [], []
    for c in codes:
        if c in have:
            matched.append(c)
        elif c in locators:
            located.append(c)
        else:
            unmatched.append(c)
    return matched, located, unmatched


def unmatched_report(codes, names=None):
    """A plain record of what could not be placed, for the methodology note."""
    matched, located, unmatched = match(codes)
    names = names or {}
    return {
        "requested": len(codes),
        "drawn_as_polygon": sorted(matched),
        "drawn_as_locator_point": sorted(located),
        "not_placed": sorted(unmatched),
        "note": ("Locator points are used where the 110m basemap has no polygon for an "
                 "economy. Anything under 'not_placed' is absent from the map and must "
                 "be stated in the text."),
        "unplaced_names": [names.get(c, c) for c in unmatched],
    }


def _with_notes(chart, unmatched):
    """Attach the attribution and any unplaced economies before the height is set.

    A figure that will be placed inside a card whose own footer carries the attribution
    can set `attribution: False`. The obligation does not go away; it moves.
    """
    chart = dict(chart)
    notes = list(chart.get("footer", []))
    if unmatched:
        notes.append("Not placed on the map: " + ", ".join(unmatched) + ".")
    if chart.get("attribution", True) and ATTRIBUTION not in notes:
        notes.append(ATTRIBUTION)
    chart["footer"] = notes
    return chart


def _frame(chart, plot_h, width, legend_rows=0):
    return static._frame(chart, plot_h, width, legend_rows)


def fit_bounds(gdf, codes, locators, pad=8.0):
    """Frame the map on the economies being shown, not on the whole globe.

    A world frame spends most of its area on ocean. Fitting to the selection makes the
    marked economies legible at card size without cropping any of them.
    """
    sel = gdf[gdf["ADM0_A3"].isin(codes) | gdf["ISO_A3"].isin(codes)]
    xs, ys = [], []
    if len(sel):
        w, s_, e, n = sel.total_bounds
        xs += [w, e]
        ys += [s_, n]
    for code in codes:
        pt = locators.get(code)
        if pt:
            xs.append(pt["lon"])
            ys.append(pt["lat"])
    if not xs:
        return REGIONS["world"]
    return (max(-180, min(xs) - pad), max(-60, min(ys) - pad),
            min(180, max(xs) + pad), min(85, max(ys) + pad))


def _draw_base(ax, gdf, bounds, face=None, edge=None):
    face = face or P.NO_DATA
    edge = edge or P.PAGE
    gdf.plot(ax=ax, facecolor=face, edgecolor=edge, linewidth=0.4, zorder=1)
    w, s, e, n = bounds
    ax.set_xlim(w, e)
    ax.set_ylim(s, n)
    ax.set_aspect(1.0)
    ax.set_axis_off()


def release_map(chart, width=7.5, region="world", mode="light"):
    """Binary membership: in this release, or not in this release."""
    gdf = load_basemap()
    locators = load_locators()
    codes = [r["category"] for r in chart["rows"]]
    matched, located, unmatched = match(codes, gdf)
    chart = _with_notes(chart, unmatched)

    ink = P.INK if mode == "light" else P.DARK_INK
    page = P.PAGE if mode == "light" else P.MIDNIGHT
    rest = P.NO_DATA if mode == "light" else P.DARK_LAND
    marked = P.BRAND_MID if mode == "light" else P.ICE_BLUE

    bounds = (fit_bounds(gdf, matched + located, locators) if region == "fit"
              else REGIONS.get(region, REGIONS["world"]))
    plot_h = width * (bounds[3] - bounds[1]) / (bounds[2] - bounds[0]) * 1.02
    fig, top, bottom = _frame(chart, plot_h, width, 1)
    ax = fig.add_axes([0.02, bottom / fig.get_figheight(), 0.96,
                       plot_h / fig.get_figheight()])
    fig.patch.set_facecolor(page)
    ax.set_facecolor(page)
    _draw_base(ax, gdf, bounds, face=rest, edge=page)

    sel = gdf[gdf["code"].isin(matched) | gdf["ISO_A3"].isin(matched)]
    sel.plot(ax=ax, facecolor=marked, edgecolor=page, linewidth=0.4, zorder=2)

    for code in located:
        pt = locators[code]
        ax.scatter([pt["lon"]], [pt["lat"]], s=46, facecolor=marked,
                   edgecolor=page, linewidth=1.2, zorder=4)
        import matplotlib.patheffects as pe
        ax.annotate(pt["name"], (pt["lon"], pt["lat"]), xytext=(8, -2),
                    textcoords="offset points", fontsize=7.6, color=ink, zorder=5,
                    path_effects=[pe.withStroke(linewidth=2.6, foreground=page)])

    handles = [Patch(facecolor=marked, edgecolor=page, label="In this release"),
               Patch(facecolor=rest, edgecolor=page, label="Not in this release")]
    if located:
        handles.append(Line2D([], [], marker="o", linestyle="", markersize=6,
                              markerfacecolor=marked, markeredgecolor=page,
                              label="Shown as a locator point"))
    leg = ax.legend(handles=handles, loc="upper left", frameon=False,
                    fontsize=P.TYPE["legend"], handlelength=1.1,
                    bbox_transform=fig.transFigure,
                    bbox_to_anchor=(0.02, 1 - (0.76 if chart.get("subtitle") else 0.48)
                                    / fig.get_figheight()))
    for t in leg.get_texts():
        t.set_color(P.INK_2 if mode == "light" else P.ICE_BLUE)

    _titles(fig, chart, bottom, mode)
    return fig, {"polygons": matched, "locators": located, "unmatched": unmatched}


def choropleth(chart, width=7.5, region="world", mode="light", series=None):
    """Continuous magnitude. Missing is drawn in the reserved no-data grey, never a
    light step of the ramp, so 'low' and 'unknown' cannot be confused."""
    gdf = load_basemap()
    s = series or chart["series"][0]
    values = {r["category"]: r["values"].get(s) for r in chart["rows"]}
    present = {k: v for k, v in values.items() if v is not None}
    if not present:
        raise ValueError("no values to map")
    matched, located, unmatched = match(list(values), gdf)
    chart = _with_notes(chart, unmatched)

    page = P.PAGE if mode == "light" else P.MIDNIGHT
    rest = P.NO_DATA if mode == "light" else P.DARK_LAND
    cmap = LinearSegmentedColormap.from_list("erct_seq", P.SEQUENTIAL)
    norm = Normalize(vmin=min(present.values()), vmax=max(present.values()))

    bounds = REGIONS.get(region, REGIONS["world"])
    plot_h = width * (bounds[3] - bounds[1]) / (bounds[2] - bounds[0]) * 1.02
    fig, top, bottom = _frame(chart, plot_h + 0.45, width, 0)
    ax = fig.add_axes([0.02, (bottom + 0.42) / fig.get_figheight(), 0.96,
                       plot_h / fig.get_figheight()])
    fig.patch.set_facecolor(page)
    _draw_base(ax, gdf, bounds, face=rest, edge=page)

    for code, v in present.items():
        sel = gdf[(gdf["code"] == code) | (gdf["ISO_A3"] == code)]
        if len(sel):
            sel.plot(ax=ax, facecolor=cmap(norm(v)), edgecolor=page,
                     linewidth=0.4, zorder=2)

    cax = fig.add_axes([0.02, (bottom + 0.06) / fig.get_figheight(), 0.42,
                        0.16 / fig.get_figheight()])
    import numpy as np
    cax.imshow(np.linspace(0, 1, 256).reshape(1, -1), aspect="auto", cmap=cmap)
    cax.set_yticks([])
    cax.set_xticks([0, 255])
    cax.set_xticklabels([static.fmt(norm.vmin, chart["decimals"], chart["unit"]),
                         static.fmt(norm.vmax, chart["decimals"], chart["unit"])])
    cax.tick_params(length=0, labelsize=8, colors=P.INK_2 if mode == "light"
                    else P.ICE_BLUE)
    for side in cax.spines.values():
        side.set_visible(False)
    fig.text(0.46, (bottom + 0.1) / fig.get_figheight(), "No data",
             fontsize=8, color=P.INK_MUTED, va="bottom")
    fig.patches.append(plt.Rectangle(
        (0.52, (bottom + 0.06) / fig.get_figheight()), 0.03,
        0.16 / fig.get_figheight(), transform=fig.transFigure,
        facecolor=rest, edgecolor=page))

    _titles(fig, chart, bottom, mode)
    return fig, {"polygons": matched, "locators": located, "unmatched": unmatched}


def symbol_map(chart, width=7.5, region="world", mode="light", series=None,
               max_size=620):
    """Proportional symbols, for a magnitude that should not colour a whole country,
    and for city-level observations that are not national estimates."""
    gdf = load_basemap()
    locators = load_locators()
    s = series or chart["series"][0]
    page = P.PAGE if mode == "light" else P.MIDNIGHT
    rest = P.NO_DATA if mode == "light" else P.DARK_LAND
    marked = P.BRAND_MID if mode == "light" else P.ICE_BLUE

    chart = _with_notes(chart, [])
    points = []
    for r in chart["rows"]:
        v = r["values"].get(s)
        if v is None:
            continue
        code = r["category"]
        if "lon" in r and "lat" in r:
            points.append((r.get("label", code), r["lon"], r["lat"], v))
            continue
        sel = gdf[(gdf["code"] == code) | (gdf["ISO_A3"] == code)]
        if len(sel):
            rep = sel.geometry.iloc[0].representative_point()
            points.append((code, rep.x, rep.y, v))
        elif code in locators:
            points.append((code, locators[code]["lon"], locators[code]["lat"], v))
    if not points:
        raise ValueError("nothing to place on the map")

    vmax = max(p[3] for p in points)
    bounds = REGIONS.get(region, REGIONS["world"])
    plot_h = width * (bounds[3] - bounds[1]) / (bounds[2] - bounds[0]) * 1.02
    fig, top, bottom = _frame(chart, plot_h, width, 0)
    ax = fig.add_axes([0.02, bottom / fig.get_figheight(), 0.96,
                       plot_h / fig.get_figheight()])
    fig.patch.set_facecolor(page)
    _draw_base(ax, gdf, bounds, face=rest, edge=page)
    for label, lon, lat, v in points:
        ax.scatter([lon], [lat], s=max(26, max_size * (v / vmax)), facecolor=marked,
                   edgecolor=page, linewidth=1.0, alpha=0.88, zorder=3)
    _titles(fig, chart, bottom, mode)
    return fig, {"plotted": [p[0] for p in points]}


def _titles(fig, chart, bottom, mode, extra=()):
    ink = P.INK if mode == "light" else P.DARK_INK
    ink2 = P.INK_2 if mode == "light" else P.ICE_BLUE
    muted = P.INK_MUTED if mode == "light" else P.DARK_MUTED
    h = fig.get_figheight()
    y = 1 - 0.28 / h
    fig.text(0.02, y, chart["title"], ha="left", va="top", color=ink,
             fontsize=P.TYPE["figure_title"], fontweight="semibold", wrap=True)
    if chart.get("subtitle"):
        fig.text(0.02, y - 0.30 / h, chart["subtitle"], ha="left", va="top",
                 color=ink2, fontsize=P.TYPE["figure_subtitle"], wrap=True)
    lines = list(chart.get("footer", [])) + list(extra)
    import textwrap
    chars = max(40, int(fig.get_figwidth() * 72 / (P.TYPE["footnote"] * 0.5)))
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, chars) or [""])
    fy = (bottom - 0.10) / h
    for line in wrapped:
        fy -= 0.155 / h
        fig.text(0.02, fy, line, ha="left", va="top", color=muted,
                 fontsize=P.TYPE["footnote"])


def export_geojson(simplify=0.4, decimals=3):
    """A compact world outline for an interactive map, small enough to inline.

    Both code columns travel. Natural Earth's own code and the ISO code disagree for
    eight territories, South Sudan among them, so matching on one alone drops an
    economy from the interactive map while leaving it on the static one. Nothing else
    travels: no attribute a reader could mistake for data. Simplification is for file size and is stated wherever the map
    appears.
    """
    import re
    gdf = load_basemap()[["ADM0_A3", "ISO_A3", "NAME", "geometry"]].copy()
    gdf["geometry"] = gdf.geometry.simplify(simplify, preserve_topology=True)
    text = gdf.to_json()
    text = re.sub(rf"(-?\d+\.\d{{{decimals}}})\d+", r"\1", text)
    data = json.loads(text)
    data["erct_note"] = (f"Natural Earth 110m, simplified to {simplify} degrees for "
                         f"display. Outlines only.")
    return data


RENDERERS = {"release_map": release_map, "choropleth": choropleth,
             "symbol_map": symbol_map}


def render(chart, out_dir, width=7.5, dpi=300, region="world", mode="light", **kw):
    kind = chart.get("type", "release_map")
    if kind not in RENDERERS:
        raise ValueError(f"no map renderer for {kind!r}; have {sorted(RENDERERS)}")
    static.apply_style()
    # Footnote space has to account for the attribution line that every map carries.
    chart = dict(chart)
    chart.setdefault("footer", [])
    fig, report = RENDERERS[kind](chart, width=width, region=region, mode=mode, **kw)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    page = P.PAGE if mode == "light" else P.MIDNIGHT
    png, svg = out / "map.png", out / "map.svg"
    fig.savefig(png, dpi=dpi, facecolor=page)
    fig.savefig(svg, facecolor=page)
    plt.close(fig)
    (out / "geography_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return png, svg, report
