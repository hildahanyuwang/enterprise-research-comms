"""Static renderers. One chart specification in, PNG and SVG out.

Every renderer reads the chart dictionary written by the analysis step and plots the
values it finds there. None of them aggregates, interpolates, fits a line, or invents
an interval. A renderer that changed a number would make the findings file a lie.

Choosing the shape is the analyst's job, but the defaults encode the usual answer:
a ranking is a horizontal bar, two points per category is a dumbbell, a measure with
no meaningful zero is a dot plot, many categories across two periods is a slope, a
matrix is a heatmap, and more than about four series is small multiples rather than
one crowded panel.
"""

from __future__ import annotations

import math
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from contextlib import contextmanager
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

from .. import palette as P
from . import _labels

SURFACE = P.PAGE


def available_fonts():
    """The preferred families that are actually installed, so matplotlib does not warn
    once per text object about a webfont the operating system has never seen."""
    import matplotlib.font_manager as fm
    installed = {f.name for f in fm.fontManager.ttflist}
    found = [f for f in P.FONT_STACK if f in installed]
    return found or ["DejaVu Sans"]


@contextmanager
def theme(mode: str):
    """Draw in one of the two modes.

    The renderers read their colours from the palette module by name. Rather than
    thread a mode through thirty call sites, the mode's tokens are bound onto those
    names for the duration of one render and put back afterwards, so the default stays
    Editorial Light and nothing leaks between figures.
    """
    if mode != "dark":
        yield
        return
    global SURFACE
    t = P.mode_tokens("dark")
    swap = {"PAGE": t["page"], "INK": t["ink"], "INK_BODY": t["ink_2"],
            "INK_2": t["ink_2"], "INK_MUTED": t["muted"], "GRID": t["grid"],
            "RULE": t["rule"], "RULE_STRONG": t["rule"], "SERIES": t["series"],
            "MUTED_MARK": t["muted"], "NO_DATA": t["no_data"],
            "TINT": t["panel"], "ACCENT_MARK": t["accent"]}
    saved = {k: getattr(P, k) for k in swap if hasattr(P, k)}
    saved_surface = SURFACE
    try:
        for k, v in swap.items():
            setattr(P, k, v)
        SURFACE = t["page"]
        yield
    finally:
        for k, v in saved.items():
            setattr(P, k, v)
        SURFACE = saved_surface


def apply_style():
    plt.rcParams.update({
        "font.family": available_fonts(),
        "font.size": P.TYPE["axis"],
        "axes.facecolor": SURFACE,
        "figure.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "savefig.edgecolor": SURFACE,
        "axes.edgecolor": P.RULE_STRONG,
        "axes.linewidth": 0.8,
        "axes.labelcolor": P.INK_2,
        "text.color": P.INK,
        "xtick.color": P.INK_MUTED,
        "ytick.color": P.INK_2,
        "xtick.labelsize": P.TYPE["tick"],
        "ytick.labelsize": P.TYPE["tick"],
        "svg.fonttype": "none",
        "figure.autolayout": False,
    })


def fmt(v, decimals, unit):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    s = f"{v:,.{decimals}f}"
    return f"{s}%" if unit.strip() == "%" else s


def matrix(chart):
    """(categories, series, values[cat][series]) with missing values kept as None."""
    cats = [r["category"] for r in chart["rows"]]
    series = chart["series"]
    vals = {r["category"]: {s: r["values"].get(s) for s in series} for r in chart["rows"]}
    return cats, series, vals


def _present(vals, cats, series):
    out = []
    for c in cats:
        for s in series:
            v = vals[c][s]
            if v is not None:
                out.append(v)
    return out


def _legend(fig, ax, labels, colors, ncols, y, markers=None):
    markers = markers or ["s"] * len(labels)
    handles = [Line2D([], [], marker=m, linestyle="", markersize=7 if m == "s" else 9,
                      markeredgewidth=1.6 if m == "|" else 0, color=c)
               for c, m in zip(colors, markers)]
    leg = ax.legend(handles, labels, loc="upper left", ncols=ncols, frameon=False,
                    fontsize=P.TYPE["legend"], handlelength=1.0, handletextpad=0.5,
                    columnspacing=1.5, bbox_transform=fig.transFigure,
                    bbox_to_anchor=(0.02, y))
    for t in leg.get_texts():
        t.set_color(P.INK_2)


def _footer_lines(chart, width):
    """Footnotes already wrapped to the figure width, so nothing runs off the page."""
    chars = max(40, int(width * 72 / (P.TYPE["footnote"] * 0.5)))
    lines = []
    for note in chart.get("footer", []):
        lines.extend(textwrap.wrap(note, chars) or [""])
    return lines


def _titled(chart):
    return bool(chart.get("title") or chart.get("subtitle"))


def _text_inches(text, size):
    return _labels.text_inches(text, size, available_fonts())


def _wrapped_lines(text, inches, size):
    return _labels.wrapped_lines(text, inches, size, available_fonts())


def _fit_labels(cats, width, size=None):
    return _labels.fit(cats, width, size or P.TYPE["tick"], available_fonts())


def _label_inches(cats, width, floor=1.4, cap=0.42):
    """Room for the longest category label, rather than a fixed guess.

    A fixed left margin clips "Consumer prices higher in 2024 than in 2021" and wastes
    half the panel on "China"."""
    return _labels.gutter_inches(cats, width, P.TYPE["tick"], available_fonts(),
                                 floor=floor, cap=cap)


def _row_pitch(cats, width, base):
    return _labels.row_pitch(cats, width, P.TYPE["tick"], available_fonts(), base)


def _frame(chart, plot_h, width, legend_rows=0):
    """Title block on top, footnotes at the bottom, plot in between. Inches throughout,
    so nothing collides when a title wraps or a footnote is added.

    The title band is measured rather than assumed. At a narrow width a title wraps to
    two or three lines, and a fixed band puts the subtitle underneath it.

    A figure rendered without a title keeps no room for one. Briefs and web pages set
    the caption in the page's own type, and the reserved band would read as a gap."""
    if _titled(chart):
        title_lines = _wrapped_lines(chart.get("title", ""), width - 0.2,
                                     P.TYPE["figure_title"])
        sub_lines = _wrapped_lines(chart.get("subtitle", ""), width - 0.2,
                                   P.TYPE["figure_subtitle"])
        top = (0.30
               + title_lines * P.TYPE["figure_title"] * 1.32 / 72
               + sub_lines * P.TYPE["figure_subtitle"] * 1.38 / 72
               + (0.10 if sub_lines else 0.0)
               + 0.26 * legend_rows)
    else:
        top = 0.12 + 0.26 * legend_rows
    bottom = 0.34 + 0.155 * len(_footer_lines(chart, width))
    fig = plt.figure(figsize=(width, top + plot_h + bottom))
    return fig, top, bottom


def _legend_y(chart, fig):
    """Just under the title block, or at the top edge when there is no title block."""
    h, w = fig.get_figheight(), fig.get_figwidth()
    if not _titled(chart):
        return 1 - 0.18 / h
    lines = (_wrapped_lines(chart.get("title", ""), w - 0.2, P.TYPE["figure_title"])
             * P.TYPE["figure_title"] * 1.32 / 72)
    if chart.get("subtitle"):
        lines += (_wrapped_lines(chart["subtitle"], w - 0.2, P.TYPE["figure_subtitle"])
                  * P.TYPE["figure_subtitle"] * 1.38 / 72) + 0.08
    return 1 - (0.26 + lines) / h


def _title_and_footer(fig, chart, bottom):
    h, w = fig.get_figheight(), fig.get_figwidth()
    y = 1 - 0.28 / h
    fig.text(0.02, y, chart["title"], ha="left", va="top", color=P.INK,
             fontsize=P.TYPE["figure_title"], fontweight="semibold", wrap=True)
    if chart.get("subtitle"):
        lines = _wrapped_lines(chart["title"], w - 0.2, P.TYPE["figure_title"])
        drop = max(0.30, lines * P.TYPE["figure_title"] * 1.32 / 72 + 0.04)
        fig.text(0.02, y - drop / h, chart["subtitle"], ha="left", va="top",
                 color=P.INK_2, fontsize=P.TYPE["figure_subtitle"], wrap=True)
    fy = (bottom - 0.10) / h
    for line in _footer_lines(chart, fig.get_figwidth()):
        fy -= 0.155 / h
        fig.text(0.02, fy, line, ha="left", va="top", color=P.INK_MUTED,
                 fontsize=P.TYPE["footnote"])


def _tidy(ax, horizontal, unit, labelled, grid_axis):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if horizontal:
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=6)
    else:
        ax.tick_params(axis="x", length=0, pad=6)
    axis = ax.xaxis if grid_axis == "x" else ax.yaxis
    if labelled:
        axis.set_ticks([])
        ax.grid(False)
        if horizontal:
            ax.spines["bottom"].set_visible(False)
    else:
        getattr(ax, f"{grid_axis}axis").grid(True, color=P.GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        axis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
        if unit.strip() == "%":
            axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}%"))


# --- Renderers ---------------------------------------------------------------------

def _bars(chart, width, horizontal):
    cats, series, vals = matrix(chart)
    n_s, n_c = len(series), len(cats)
    labelled = chart.get("labels", "auto") == "all" or (
        chart.get("labels", "auto") == "auto" and n_s * n_c <= 16)
    colors = [P.series_color(i) for i in range(n_s)]
    entry = max((len(s) * 0.073 + 0.42) for s in series) if n_s > 1 else 0
    ncols = max(1, min(n_s, int((width - 0.3) // entry))) if n_s > 1 else 1
    rows_of_legend = -(-n_s // ncols) if n_s > 1 else 0

    pitch = _row_pitch(cats, width, 1.0) if horizontal else 1.0
    plot_h = (max(1.5, n_c * pitch * (0.52 if n_s == 1 else 0.28 * n_s + 0.22)) if horizontal
              else chart.get("height", 4.2))
    fig, top, bottom = _frame(chart, plot_h, width, rows_of_legend)
    left = (_label_inches(cats, width) if horizontal else 0.80) / width
    ax = fig.add_axes([left, bottom / fig.get_figheight(),
                       1 - left - 0.30 / width, plot_h / fig.get_figheight()])

    slot = 0.80 / n_s
    thick = min(slot * 0.80, 0.28 if n_s > 1 else 0.44)
    # Counts out of a shared total read as "87 of 174" only when the 174 is on the
    # page. Drawn as a track behind each bar, the denominator stops the rows being
    # compared against the longest bar by accident.
    total = chart.get("total")
    if horizontal and total and n_s == 1:
        ax.barh(range(n_c), [total] * n_c, height=thick, color=P.NO_DATA, zorder=1)
    for i, s in enumerate(series):
        offset = (i - (n_s - 1) / 2) * slot
        v = [vals[c][s] for c in cats]
        if chart.get("highlight") and n_s == 1:
            color = [colors[0] if c == chart["highlight"] else P.MUTED_MARK for c in cats]
        else:
            color = colors[i]
        locs = [p + offset for p in range(n_c)]
        draw = ax.barh if horizontal else ax.bar
        kw = {"height": thick} if horizontal else {"width": thick}
        draw(locs, [0 if x is None else x for x in v], color=color, zorder=3, **kw)
        for loc, x, c in zip(locs, v, cats):
            if x is None:
                tx, ty = (0, loc) if horizontal else (loc, 0)
                ax.annotate("no data", (tx, ty), xytext=(6, 0) if horizontal else (0, 4),
                            textcoords="offset points",
                            ha="left" if horizontal else "center",
                            va="center" if horizontal else "bottom",
                            fontsize=P.TYPE["footnote"], color=P.INK_MUTED, style="italic")
            elif labelled:
                t = fmt(x, chart["decimals"], chart["unit"])
                if horizontal:
                    ax.text(x, loc, "  " + t, va="center", ha="left",
                            fontsize=P.TYPE["value_label"], color=P.INK_2, zorder=4)
                else:
                    ax.text(loc, x, t, va="bottom", ha="center",
                            fontsize=P.TYPE["value_label"], color=P.INK_2, zorder=4)

    if horizontal:
        ax.set_yticks(range(n_c), _fit_labels(cats, width))
        ax.invert_yaxis()
        ax.margins(x=0.16 if labelled else 0.04)
    else:
        ax.set_xticks(range(n_c), cats)
        ax.margins(y=0.18)
    _tidy(ax, horizontal, chart["unit"], labelled, "x" if horizontal else "y")
    if n_s > 1:
        _legend(fig, ax, series, colors, ncols,
                _legend_y(chart, fig))
    _title_and_footer(fig, chart, bottom)
    return fig


def _line(chart, width):
    cats, series, vals = matrix(chart)
    n_s, n_c = len(series), len(cats)
    colors = [P.series_color(i) for i in range(n_s)]
    entry = max((len(s) * 0.073 + 0.42) for s in series) if n_s > 1 else 0
    ncols = max(1, min(n_s, int((width - 0.3) // entry))) if n_s > 1 else 1
    rows_of_legend = -(-n_s // ncols) if n_s > 1 else 0
    plot_h = chart.get("height", 3.4)
    fig, top, bottom = _frame(chart, plot_h, width, rows_of_legend)
    left = 0.80 / width
    ax = fig.add_axes([left, bottom / fig.get_figheight(),
                       1 - left - 0.52 / width, plot_h / fig.get_figheight()])

    numeric = all(str(c).replace(".", "").isdigit() for c in cats)
    xs = [float(c) for c in cats] if numeric else list(range(n_c))
    for i, s in enumerate(series):
        pts = [(x, vals[c][s]) for x, c in zip(xs, cats) if vals[c][s] is not None]
        if not pts:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=colors[i], linewidth=2,
                marker="o", markersize=6, markeredgecolor=SURFACE, markeredgewidth=2,
                zorder=3, solid_capstyle="round")
        ax.annotate(fmt(pts[-1][1], chart["decimals"], chart["unit"]), pts[-1],
                    textcoords="offset points", xytext=(8, 0), va="center",
                    fontsize=P.TYPE["value_label"], color=P.INK_2)
    ax.set_xticks(xs, cats)
    _tidy(ax, False, chart["unit"], False, "y")
    ax.margins(x=0.10)
    if n_s > 1:
        _legend(fig, ax, series, colors, ncols,
                _legend_y(chart, fig))
    _title_and_footer(fig, chart, bottom)
    return fig


def _dumbbell(chart, width):
    """Two observations per category, with the distance between them as the subject."""
    cats, series, vals = matrix(chart)
    if len(series) != 2:
        raise ValueError(f"a dumbbell needs exactly two series, got {len(series)}: {series}")
    left_s, right_s = series
    colors = [P.series_color(0), P.series_color(1)]
    n_c = len(cats)
    plot_h = max(1.05, n_c * _row_pitch(cats, width, 0.52))
    fig, top, bottom = _frame(chart, plot_h, width, 1)
    left = _label_inches(cats, width) / width
    ax = fig.add_axes([left, bottom / fig.get_figheight(),
                       1 - left - 0.62 / width, plot_h / fig.get_figheight()])

    ref = chart.get("reference") or {}
    ref_vals = ref.get("values") or {}
    focus = chart.get("highlight")
    # The gap labels sit in one column at the right rather than each against its own
    # row's far end. Ragged labels read as a second, meaningless data series.
    ends = [max(vals[c][left_s], vals[c][right_s]) for c in cats
            if vals[c][left_s] is not None and vals[c][right_s] is not None]
    label_x = max(ends) if ends else 0
    for i, c in enumerate(cats):
        if c in ref_vals:
            ax.plot([ref_vals[c]] * 2, [i - 0.26, i + 0.26], color=P.INK_MUTED,
                    linewidth=1.6, zorder=4, solid_capstyle="butt")
        a, b = vals[c][left_s], vals[c][right_s]
        if a is None or b is None:
            ax.annotate("no data for both periods", (0, i), xytext=(6, 0),
                        textcoords="offset points", va="center",
                        fontsize=P.TYPE["footnote"], color=P.INK_MUTED, style="italic")
            continue
        # The highlighted row is marked by a band and a stronger connector, not by
        # draining the colour out of the others. A title that says "sixteen of
        # seventeen fell" needs those sixteen to stay readable; greying them would
        # leave the legend explaining two colours that survive on one row.
        on = focus is not None and str(c) == str(focus)
        if on:
            ax.axhspan(i - 0.46, i + 0.46, color=P.TINT, zorder=0)
        ax.plot([a, b], [i, i], color=P.ACCENT_MARK if on else P.RULE_STRONG,
                linewidth=2.6 if on else 2.0, zorder=2, solid_capstyle="round")
        ax.scatter([a], [i], s=62, color=colors[0], zorder=3,
                   edgecolor=SURFACE, linewidth=1.6)
        ax.scatter([b], [i], s=62, color=colors[1], zorder=3,
                   edgecolor=SURFACE, linewidth=1.6)
        gap = b - a
        ax.annotate(f"{gap:+,.{chart['decimals']}f}"
                    + (" pp" if chart["unit"].strip() == "%" else ""),
                    (label_x, i), xytext=(12, 0), textcoords="offset points",
                    va="center", fontsize=P.TYPE["value_label"],
                    color=P.ACCENT_MARK if on else P.INK_2,
                    fontweight="semibold" if on else "normal")
    ax.set_yticks(range(n_c), _fit_labels(cats, width))
    if focus is not None:
        for tick, c in zip(ax.get_yticklabels(), cats):
            if str(c) == str(focus):
                tick.set_color(P.ACCENT_MARK)
                tick.set_fontweight("semibold")
    ax.set_ylim(n_c - 0.5, -0.5)
    _tidy(ax, True, chart["unit"], False, "x")
    ax.margins(x=0.12)
    keys, marks, cols = list(series), ["s", "s"], list(colors)
    if ref_vals:
        keys.append(ref.get("label") or "Comparison")
        marks.append("|")
        cols.append(P.INK_MUTED)
    _legend(fig, ax, keys, cols, len(keys),
            _legend_y(chart, fig), marks)
    _title_and_footer(fig, chart, bottom)
    return fig


def _dot(chart, width):
    """A ranking whose measure has no meaningful zero, so a bar would mislead."""
    cats, series, vals = matrix(chart)
    colors = [P.series_color(i) for i in range(len(series))]
    n_c = len(cats)
    plot_h = max(1.05, n_c * _row_pitch(cats, width, 0.46))
    fig, top, bottom = _frame(chart, plot_h, width, 1 if len(series) > 1 else 0)
    left = _label_inches(cats, width) / width
    ax = fig.add_axes([left, bottom / fig.get_figheight(),
                       1 - left - 0.55 / width, plot_h / fig.get_figheight()])
    for i in range(n_c):
        ax.axhline(i, color=P.GRID, linewidth=0.8, zorder=1)
    for si, s in enumerate(series):
        for i, c in enumerate(cats):
            v = vals[c][s]
            if v is None:
                continue
            color = (colors[si] if not chart.get("highlight") or c == chart["highlight"]
                     else P.MUTED_MARK)
            ax.scatter([v], [i], s=70, color=color, zorder=3,
                       edgecolor=SURFACE, linewidth=1.6)
            if len(series) == 1:
                ax.annotate(fmt(v, chart["decimals"], chart["unit"]), (v, i),
                            xytext=(10, 0), textcoords="offset points", va="center",
                            fontsize=P.TYPE["value_label"], color=P.INK_2)
    ax.set_yticks(range(n_c), _fit_labels(cats, width))
    ax.set_ylim(n_c - 0.5, -0.5)
    _tidy(ax, True, chart["unit"], False, "x")
    ax.margins(x=0.14)
    if len(series) > 1:
        _legend(fig, ax, series, colors, min(len(series), 4),
                _legend_y(chart, fig))
    _title_and_footer(fig, chart, bottom)
    return fig


def _slope(chart, width):
    """Every category as its own line between two periods. Crossings are the point."""
    cats, series, vals = matrix(chart)
    if len(series) != 2:
        raise ValueError(f"a slope chart needs exactly two series, got {series}")
    a_s, b_s = series
    plot_h = chart.get("height", 4.0)
    fig, top, bottom = _frame(chart, plot_h, width, 0)
    ax = fig.add_axes([1.5 / width, bottom / fig.get_figheight(),
                       1 - 3.1 / width, plot_h / fig.get_figheight()])
    for i, c in enumerate(cats):
        a, b = vals[c][a_s], vals[c][b_s]
        if a is None or b is None:
            continue
        color = (P.series_color(0) if not chart.get("highlight") or c == chart["highlight"]
                 else P.MUTED_MARK)
        ax.plot([0, 1], [a, b], color=color, linewidth=2, marker="o", markersize=5.5,
                markeredgecolor=SURFACE, markeredgewidth=1.6, zorder=3)
        ax.annotate(f"{c}  {fmt(a, chart['decimals'], chart['unit'])}", (0, a),
                    xytext=(-9, 0), textcoords="offset points", ha="right", va="center",
                    fontsize=P.TYPE["value_label"], color=P.INK_2)
        ax.annotate(f"{fmt(b, chart['decimals'], chart['unit'])}  {c}", (1, b),
                    xytext=(9, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=P.TYPE["value_label"], color=P.INK_2)
    ax.set_xlim(-0.08, 1.08)
    ax.set_xticks([0, 1], [a_s, b_s])
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_yticks([])
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.margins(y=0.14)
    _title_and_footer(fig, chart, bottom)
    return fig


def _small_multiples(chart, width):
    """One panel per series, same axis in every panel so the panels are comparable."""
    cats, series, vals = matrix(chart)
    n_s = len(series)
    cols = min(3, n_s)
    rows = -(-n_s // cols)
    present = _present(vals, cats, series)
    vmax = max(present) * 1.18 if present else 1
    panel_h = max(1.2, len(cats) * 0.26 + 0.5)
    plot_h = rows * panel_h + (rows - 1) * 0.34
    fig, top, bottom = _frame(chart, plot_h, width, 1.4)
    gs = fig.add_gridspec(rows, cols, left=1.55 / width, right=1 - 0.40 / width,
                          bottom=bottom / fig.get_figheight(),
                          top=(bottom + plot_h) / fig.get_figheight(),
                          wspace=0.42, hspace=0.55)
    for i, s in enumerate(series):
        ax = fig.add_subplot(gs[i // cols, i % cols])
        v = [vals[c][s] for c in cats]
        ax.barh(range(len(cats)), [0 if x is None else x for x in v], height=0.55,
                color=P.series_color(i), zorder=3)
        for j, x in enumerate(v):
            if x is None:
                ax.annotate("no data", (0, j), xytext=(4, 0), textcoords="offset points",
                            va="center", fontsize=7.2, color=P.INK_MUTED, style="italic")
        ax.set_xlim(0, vmax)
        ax.set_yticks(range(len(cats)), cats if i % cols == 0 else [""] * len(cats))
        ax.invert_yaxis()
        wrap = max(12, int((width - 2.1) / cols * 9.5))
        ax.set_title("\n".join(textwrap.wrap(s, wrap)), fontsize=8.6, color=P.INK,
                     loc="left", pad=5)
        ax.tick_params(axis="y", length=0, pad=4, labelsize=8.4)
        ax.xaxis.grid(True, color=P.GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=3, steps=[1, 2, 5, 10]))
        if chart["unit"].strip() == "%":
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}%"))
        ax.tick_params(axis="x", labelsize=8.2)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
    _title_and_footer(fig, chart, bottom)
    return fig


def _heatmap(chart, width):
    """A matrix where the comparison is across both axes at once."""
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    cats, series, vals = matrix(chart)
    present = _present(vals, cats, series)
    if not present:
        raise ValueError("nothing to plot")
    cmap = LinearSegmentedColormap.from_list("erct_seq", P.SEQUENTIAL)
    norm = Normalize(vmin=min(present), vmax=max(present))
    plot_h = max(1.4, len(cats) * 0.42 + 0.5)
    fig, top, bottom = _frame(chart, plot_h, width, 0)
    left = _label_inches(cats, width) / width
    ax = fig.add_axes([left, bottom / fig.get_figheight(),
                       1 - left - 0.30 / width, plot_h / fig.get_figheight()])
    for i, c in enumerate(cats):
        for j, s in enumerate(series):
            v = vals[c][s]
            if v is None:
                ax.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=P.NO_DATA,
                                           edgecolor=SURFACE, linewidth=2, zorder=2))
                ax.text(j + 0.5, i + 0.5, "no data", ha="center", va="center",
                        fontsize=7.4, color=P.INK_MUTED, style="italic", zorder=3)
                continue
            rgba = cmap(norm(v))
            ax.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=rgba, edgecolor=SURFACE,
                                       linewidth=2, zorder=2))
            lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            ax.text(j + 0.5, i + 0.5, fmt(v, chart["decimals"], chart["unit"]),
                    ha="center", va="center", fontsize=P.TYPE["value_label"],
                    color=P.PAGE if lum < 0.55 else P.INK, zorder=3)
    ax.set_xlim(0, len(series))
    ax.set_ylim(len(cats), 0)
    ax.set_xticks([j + 0.5 for j in range(len(series))], series)
    ax.set_yticks([i + 0.5 for i in range(len(cats))],
                  _fit_labels(cats, width))
    ax.xaxis.set_ticks_position("top")
    ax.tick_params(axis="both", length=0, pad=6)
    ax.tick_params(axis="x", labelsize=8.8)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    _title_and_footer(fig, chart, bottom)
    return fig


RENDERERS = {
    "barh": lambda c, w: _bars(c, w, True),
    "bar": lambda c, w: _bars(c, w, False),
    "lollipop": lambda c, w: _dot(c, w),
    "line": _line,
    "dumbbell": _dumbbell,
    "dot": _dot,
    "slope": _slope,
    "small_multiples": _small_multiples,
    "heatmap": _heatmap,
}


def render(chart: dict, out_dir: str | Path, width: float = 7.5, dpi: int = 300,
           mode: str = "light"):
    """Write chart.png and chart.svg for one chart specification."""
    kind = chart["type"]
    if kind not in RENDERERS:
        raise ValueError(f"no static renderer for chart type {kind!r}. "
                         f"Supported: {sorted(RENDERERS)}")
    with theme(mode):
        return _render_now(chart, out_dir, width, dpi)


def _render_now(chart, out_dir, width, dpi):
    apply_style()
    fig = RENDERERS[chart["type"]](chart, width)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    png, svg = out / "chart.png", out / "chart.svg"
    fig.savefig(png, dpi=dpi, facecolor=SURFACE)
    fig.savefig(svg, facecolor=SURFACE)
    plt.close(fig)
    return png, svg
