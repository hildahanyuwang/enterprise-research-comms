"""The production brief: one file that says what to make and from what.

A brief written here, by a colleague, or by another model is the same file. It carries
the editorial decisions in its front matter, the article text in its body, and nothing
else: no paths to intermediate files, no order of operations, no command flags beyond
the ones that describe a figure. What to run, and in what order, is this package's job.

The front matter is YAML. Its editorial fields are the ones `erct report` already
reads, so the same file drives the publication layout without translation.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

PRODUCTS = {"article", "brief", "newsletter", "cards", "carousel", "infographic",
            "story", "slides", "preview", "video", "release", "page"}
FIGURE_KEYS = {
    "id", "chart", "category", "value", "series", "filter", "unit", "decimals", "sort",
    "labels", "highlight", "benchmark", "reference", "reference_value", "series_labels", "title",
    "subtitle", "note", "finding", "limitation", "source", "access_date", "file",
    "sheet", "header_row", "width", "height", "dpi", "scale", "missing", "mode",
    "weight", "min_n", "keep_codes", "derivation", "total",
}
REQUIRED_FIGURE = {"id", "category", "value"}


class BriefError(ValueError):
    """A brief that cannot be produced from, with the reason a person can act on."""


def split_front_matter(text: str):
    if not text.lstrip().startswith("---"):
        return {}, text.strip()
    _, fm, body = text.split("---", 2)
    try:
        meta = yaml.safe_load(fm) or {}
    except yaml.YAMLError as e:
        raise BriefError(f"the front matter is not valid YAML: {e}") from e
    if not isinstance(meta, dict):
        raise BriefError("the front matter must be a mapping of fields to values")
    return meta, body.strip()


def _figure(raw, index, defaults, base_dir):
    if not isinstance(raw, dict):
        raise BriefError(f"figure {index + 1} must be a mapping, got {type(raw).__name__}")
    missing = REQUIRED_FIGURE - set(raw)
    if missing:
        raise BriefError(f"figure {index + 1} is missing {', '.join(sorted(missing))}. "
                         f"Every figure needs an id, a category column and a value column.")
    unknown = set(raw) - FIGURE_KEYS
    fig = dict(raw)
    fig["_unknown_keys"] = sorted(unknown)
    for key in ("file", "sheet", "header_row", "source", "access_date"):
        if fig.get(key) in (None, ""):
            fig[key] = defaults.get(key)
    if not fig.get("file"):
        raise BriefError(f"figure {fig['id']!r} has no data file, and the brief has no "
                         f"dataset.file to fall back on.")
    path = (base_dir / str(fig["file"])).resolve()
    if not path.exists():
        raise BriefError(f"figure {fig['id']!r} reads {fig['file']}, which does not "
                         f"exist at {path}")
    fig["_path"] = path
    if fig.get("derivation"):
        d = (base_dir / str(fig["derivation"])).resolve()
        if not d.exists():
            raise BriefError(f"figure {fig['id']!r} names derivation "
                             f"{fig['derivation']}, which does not exist at {d}")
        fig["derivation"] = str(d)
    if isinstance(fig.get("value"), (list, tuple)):
        fig["value"] = ",".join(str(v) for v in fig["value"])
    if isinstance(fig.get("filter"), str):
        fig["filter"] = [fig["filter"]]
    if isinstance(fig.get("note"), str):
        fig["note"] = [fig["note"]]
    return fig


def _product(raw, index, figure_ids, base_dir, body_present):
    if isinstance(raw, str):
        raw = {"type": raw}
    if not isinstance(raw, dict) or "type" not in raw:
        raise BriefError(f"product {index + 1} must name a type, one of "
                         f"{', '.join(sorted(PRODUCTS))}")
    kind = str(raw["type"]).strip().lower()
    if kind not in PRODUCTS:
        raise BriefError(f"product {index + 1} has unknown type {kind!r}. "
                         f"Valid types: {', '.join(sorted(PRODUCTS))}")
    p = dict(raw, type=kind)
    named = p.get("figures") or ([p["figure"]] if p.get("figure") else [])
    unknown = [f for f in named if f not in figure_ids]
    if unknown:
        raise BriefError(f"product {kind!r} asks for figure(s) "
                         f"{', '.join(unknown)}, which the brief does not define. "
                         f"Defined: {', '.join(figure_ids) or 'none'}")
    if kind in {"article", "brief"}:
        p["figures"] = named or list(figure_ids)
        if not p.get("body_file") and not body_present:
            raise BriefError(f"product {kind!r} needs text: either write it in the body "
                             f"of this brief, or point body_file at a markdown file.")
        if p.get("body_file"):
            path = (base_dir / str(p["body_file"])).resolve()
            if not path.exists():
                raise BriefError(f"product {kind!r} reads {p['body_file']}, which does "
                                 f"not exist at {path}")
            p["_body_path"] = path
    if kind in {"cards", "video"}:
        if not named:
            if len(figure_ids) != 1:
                raise BriefError(f"product {kind!r} needs `figure:` naming one of "
                                 f"{', '.join(figure_ids)}")
            named = [figure_ids[0]]
        p["figure"] = named[0]
    needs_spec = {"newsletter", "carousel", "release", "infographic", "story"}
    if kind in needs_spec and not p.get("file"):
        raise BriefError(f"product {kind!r} needs `file:` pointing at its spec")
    if p.get("file"):
        # `preview` works without one; given a spec it picks up the copy and alt text.
        path = (base_dir / str(p["file"])).resolve()
        if not path.exists():
            raise BriefError(f"product {kind!r} reads {p['file']}, which does not exist "
                             f"at {path}")
        p["_spec_path"] = path
    return p


class Plan:
    """A validated brief: what to compute, what to write, what to export."""

    def __init__(self, path):
        self.path = Path(path).resolve()
        if not self.path.exists():
            raise BriefError(f"no production brief at {self.path}")
        self.dir = self.path.parent
        text = self.path.read_text(encoding="utf-8")
        self.meta, self.body = split_front_matter(text)
        self.body = strip_spec_blocks(self.body)
        dataset = self.meta.get("dataset") or {}
        if isinstance(dataset, str):
            dataset = {"file": dataset}
        defaults = {"file": dataset.get("file"), "sheet": dataset.get("sheet"),
                    "header_row": dataset.get("header_row"),
                    "source": self.meta.get("source"),
                    "access_date": self.meta.get("access_date")}
        raw_figures = self.meta.get("figures") or []
        if not isinstance(raw_figures, list):
            raise BriefError("`figures:` must be a list")
        self.figures = [_figure(f, i, defaults, self.dir)
                        for i, f in enumerate(raw_figures)]
        ids = [str(f["id"]) for f in self.figures]
        duplicates = {i for i in ids if ids.count(i) > 1}
        if duplicates:
            raise BriefError(f"two figures share the id {', '.join(sorted(duplicates))}")
        raw_products = self.meta.get("products") or []
        if not isinstance(raw_products, list):
            raise BriefError("`products:` must be a list")
        self.products = [_product(p, i, ids, self.dir, bool(self.body))
                         for i, p in enumerate(raw_products)]
        if not self.products:
            raise BriefError("the brief asks for no products. Add a `products:` list, "
                             "for example: products: [article, cards]")
        self.title = self.meta.get("title") or self.path.stem

    @property
    def figure_ids(self):
        return [str(f["id"]) for f in self.figures]

    def warnings(self):
        out = []
        for f in self.figures:
            for key in f.get("_unknown_keys", []):
                out.append(f"figure {f['id']!r}: unknown key {key!r}, ignored")
        if not self.meta.get("source"):
            out.append("no `source:` in the brief; every figure must then carry its own")
        for f in self.figures:
            if not f.get("source"):
                out.append(f"figure {f['id']!r} has no source line")
            if not f.get("title"):
                out.append(f"figure {f['id']!r} has no title; it will fall back to the "
                           f"column name, which is not a finding")
        return out

    def describe(self):
        lines = [f"{self.title}",
                 f"  {len(self.figures)} figures: {', '.join(self.figure_ids)}",
                 f"  {len(self.products)} products: "
                 f"{', '.join(p['type'] for p in self.products)}"]
        for w in self.warnings():
            lines.append(f"  ! {w}")
        return "\n".join(lines)


SPEC_BLOCK = re.compile(r"^```(?:erct|production)\s*\n.*?^```\s*$",
                        re.DOTALL | re.MULTILINE)


def strip_spec_blocks(body: str) -> str:
    """Machine blocks are not article text. Remove them before anything renders."""
    return SPEC_BLOCK.sub("", body).strip()


TEMPLATE = """---
title: <the finding, as a sentence a reader could repeat>
standfirst: <two or three lines: what was measured, on whom, and what changed>
kicker: Research note
byline: <name>
byline_role: <role>
date: <d Month yyyy>
contact: <site or email>
layout: editorial
language: en
tags: <comma, separated>

audience: <who this is for, and what they will do with it>
source: <publisher, series, year, as it should print under every figure>
access_date: <yyyy-mm-dd>

dataset:
  file: data/<file>.csv
  sheet: <sheet name, for a workbook>
  header_row: 1

figures:
  - id: <short-id>
    chart: barh          # barh bar dot lollipop dumbbell slope line heatmap small_multiples
    category: <column>
    value: <column, or "2022,2024" for two periods>
    unit: "%"
    decimals: 1
    sort: desc
    title: <what the figure shows, not what the variable is called>
    subtitle: <population, unit, period>
    note:
      - <what a reader could otherwise take from it that is not true>

products:
  - type: article
    figures: [<short-id>]
  - type: cards
    figure: <short-id>
    sizes: [link, square, portrait]
---

Write the piece here. One idea per paragraph.

[figure:<short-id>]

Wrap a load-bearing sentence in double braces to make it a claim with its evidence
attached: {{a: the sentence that must be true}}
"""


def template() -> str:
    return TEMPLATE
