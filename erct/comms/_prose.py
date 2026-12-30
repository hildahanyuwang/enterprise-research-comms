"""The sentences a brief puts on a page, wherever in the brief they are written.

The check used to read the article body and nothing else. Everything else a brief
produces also carries prose: scene text in a story spec, stat labels on a card, the
headline on a slide. None of it was read, and a story scene shipped saying Russia had
moved furthest in points when Italy had.

This module collects that text so one check covers every product. It is deliberately
blunt about what counts as prose: a string long enough to make a statement, from a key
that puts text in front of a reader. Keys that hold identifiers, paths, colours and
column names are skipped, because running a factual checker over `inflation_2024` only
produces noise.
"""

from __future__ import annotations

import json
from pathlib import Path

# Keys whose values a reader sees.
TEXT_KEYS = {
    "text", "body", "heading", "title", "subtitle", "standfirst", "deck", "kicker",
    "caption", "label", "note", "notes", "summary", "lede", "intro", "quote",
    "fig_head", "fig_sub", "alt", "takeaway", "bullet", "bullets", "point", "points",
    "statement", "message", "headline", "subhead", "answer", "description",
}

# Keys that look like prose and are not: machine names, files, styling.
SKIP_KEYS = {
    "id", "file", "path", "figure", "figures", "type", "view", "sort", "mode",
    "colour", "color", "palette", "highlight", "value", "values", "series", "column",
    "columns", "category", "format", "font", "layout", "size", "sizes", "url", "link",
    "href", "src", "image", "chart", "predicate", "command",
}

MIN_WORDS = 5


def _number(value):
    try:
        return str(int(float(str(value).replace(",", ""))))
    except (TypeError, ValueError):
        return ""


def _prefix(node):
    """The number a label belongs to, so the two are checked as one statement.

    A card reads `155 — economies where inflation was lower in 2024 than in 2022`. The
    label alone states a direction with no count, which a checker can only read as a
    claim about every economy in the figure, and then report a correct card as wrong.
    """
    value = _number(node.get("value"))
    total = _number(node.get("total"))
    if value and total:
        return f"{value} of {total} "
    return f"{value} " if value else ""


def _walk(node, key, figure, out):
    if isinstance(node, dict):
        # A scene, panel or card names the figure it sits beside. Carrying that down
        # is what keeps a claim about price levels from being tested against a chart
        # of inflation rates that happens to share a year label.
        here = node.get("figure") or node.get("chart") or node.get("findings") or figure
        here = here if isinstance(here, str) else figure
        prefix = _prefix(node)
        for k, v in node.items():
            if isinstance(v, str):
                _string(v, str(k).lower(), here, out, prefix)
            else:
                _walk(v, str(k).lower(), here, out)
    elif isinstance(node, (list, tuple)):
        for v in node:
            _walk(v, key, figure, out)
    elif isinstance(node, str):
        _string(node, key, figure, out, "")


def _string(text, key, figure, out, prefix):
    if key in SKIP_KEYS or key not in TEXT_KEYS:
        return
    if len(text.split()) >= MIN_WORDS:
        out.append(((prefix + text.strip()).strip(), figure))


def strings(spec) -> list[tuple[str, str | None]]:
    """Every sentence-length string a product spec puts on a page, with its figure."""
    out: list[tuple[str, str | None]] = []
    _walk(spec, "", None, out)
    seen, unique = set(), []
    for s, fig in out:
        if (s, fig) not in seen:
            seen.add((s, fig))
            unique.append((s, fig))
    return unique


def product_prose(product: dict, base_dir: Path) -> list[tuple[str, str | None]]:
    """Prose from a product entry in the brief, including any spec file it names."""
    spec = {k: v for k, v in product.items() if not str(k).startswith("_")}
    texts = strings(spec)
    name = product.get("file")
    if name:
        path = Path(name)
        if not path.is_absolute():
            path = base_dir / path
        if path.exists() and path.suffix.lower() == ".json":
            try:
                texts += strings(json.loads(path.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                pass
    seen, unique = set(), []
    for item in texts:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique
