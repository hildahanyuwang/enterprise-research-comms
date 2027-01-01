"""Execute a production brief.

Figures are computed first, once, and written as findings files. Everything after that
reads those files: the article, the brief, the newsletter, the cards, the carousel, the
animation. A number that appears in five products was calculated in one place, and if
the data changes, all five change together or none of them do.

The prose check runs before the Word file is written, not after. A sentence the data
contradicts stops the final document and names itself, which is the only point in the
process where stopping is cheap.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from ..editorial import linter

# Only the fields `erct report` reads. Everything else in the brief is production
# instruction, and writing it into an editorial header would put it on the page.
EDITORIAL = ("title", "standfirst", "deck", "abstract", "kicker", "byline",
             "byline_role", "date", "contact", "language", "tags", "methodology",
             "limitations", "headline_value", "headline_label", "headline_note",
             "call_to_action", "source_notes", "related_links", "hero", "hero_alt",
             "image_credit")

FLAGS = {"chart": "--chart", "category": "--category", "value": "--value",
         "series": "--series", "unit": "--unit", "decimals": "--decimals",
         "sort": "--sort", "labels": "--labels", "highlight": "--highlight",
         "benchmark": "--benchmark", "title": "--title", "subtitle": "--subtitle",
         "source": "--source", "access_date": "--access-date", "sheet": "--sheet",
         "header_row": "--header-row", "width": "--width", "height": "--height",
         "dpi": "--dpi", "scale": "--scale", "mode": "--mode", "weight": "--weight",
         "min_n": "--min-n", "reference": "--reference", "total": "--total",
         "derivation": "--derivation"}
REPEATED = {"note": "--note", "finding": "--finding", "limitation": "--limitation",
            "filter": "--filter"}
PAIRED = {"series_labels": "--series-label", "reference_value": "--reference-value"}


class Step:
    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        self.ok, self.seconds, self.outputs, self.message = False, 0.0, [], ""
        # A product that needs a headless browser and cannot find one is not a
        # failure of the run. The README says the rest still builds; this is how
        # that stays true, and how the manifest records which outputs are absent.
        self.skipped = False

    def as_dict(self):
        return {"name": self.name, "kind": self.kind, "ok": self.ok,
                "skipped": self.skipped, "seconds": round(self.seconds, 2),
                "outputs": [p.name for p in self.outputs], "message": self.message}


def figure_argv(fig, out_dir):
    argv = [str(fig["_path"])]
    for key, flag in FLAGS.items():
        v = fig.get(key)
        if v in (None, ""):
            continue
        argv += [flag, str(v)]
    for key, flag in REPEATED.items():
        for v in fig.get(key) or []:
            argv += [flag, str(v)]
    for key, flag in PAIRED.items():
        for name, v in (fig.get(key) or {}).items():
            argv += [flag, f"{name}={v}"]
    if fig.get("keep_codes"):
        argv += ["--keep-codes"]
    for v in fig.get("missing") or []:
        argv += ["--missing", str(v)]
    argv += ["--id", str(fig["id"]), "--out", str(out_dir / str(fig["id"]))]
    return argv


def _editorial_brief(plan, product, out_dir):
    """A brief file carrying only editorial fields, for the publication builder."""
    meta = {k: plan.meta[k] for k in EDITORIAL if plan.meta.get(k) not in (None, "")}
    meta["layout"] = "brief" if product["type"] == "brief" else \
        plan.meta.get("layout", "editorial")
    for key in ("title", "standfirst", "kicker", "headline_value", "headline_label"):
        if product.get(key):
            meta[key] = product[key]
    body = plan.body
    if product.get("_body_path"):
        from .brief import split_front_matter, strip_spec_blocks
        extra, text = split_front_matter(
            Path(product["_body_path"]).read_text(encoding="utf-8"))
        meta.update({k: v for k, v in extra.items() if k in EDITORIAL})
        body = strip_spec_blocks(text)
    lines = ["---"]
    for key, value in meta.items():
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(v) for v in value)
        text = str(value).replace("\n", " ").strip()
        lines.append(f"{key}: {text}")
    lines += ["---", "", body, ""]
    path = out_dir / f"_{product['type']}_source.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _check_products(plan, figures_dir):
    """Run the prose check over every other product the brief asks for.

    A card, a slide and a scene in a story make the same kind of factual statement an
    article makes, against the same figures. Checking only the article left the rest
    unexamined, which is how a ranking that no figure supports reached a published
    page.
    """
    from ..contract import chart_index
    from ._prose import product_prose
    out = []
    for product in plan.products:
        if product["type"] in {"article", "brief"}:
            continue
        texts = product_prose(product, plan.dir)
        if not texts:
            continue
        cache = {}
        for text, figure in texts:
            ids = ([figure] if figure in plan.figure_ids
                   else (product.get("figures") or plan.figure_ids))
            key = tuple(ids)
            if key not in cache:
                cache[key] = chart_index(
                    [str(figures_dir / fid / "findings.json") for fid in ids])[0]
            where = f"[{product['type']}" + (f"/{figure}]" if figure else "]")
            for issue in linter.check_text(text, cache[key]):
                if issue.level == "info":
                    continue
                issue.message = f"{where} {issue.message}"
                out.append(issue)
    return out


def _findings_for(plan, product, figures_dir):
    ids = product.get("figures") or plan.figure_ids
    return [str(figures_dir / fid / "findings.json") for fid in ids]


def run(plan, out_dir, *, force=False, only=None, quiet=False) -> dict:
    """Make everything the brief asks for. Returns a manifest of what was made."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    figures_dir = out / "figures"
    products_dir = out / "products"
    steps = []

    def say(line):
        if not quiet:
            print(line, flush=True)

    # --- figures ----------------------------------------------------------------
    from ..cli_chart import main as chart_main
    for fig in plan.figures:
        step = Step(str(fig["id"]), "figure")
        started = time.perf_counter()
        try:
            code = chart_main(figure_argv(fig, figures_dir))
            folder = figures_dir / str(fig["id"])
            step.ok = code == 0 and (folder / "findings.json").exists()
            step.outputs = sorted(folder.glob("*")) if folder.exists() else []
            if not step.ok:
                step.message = f"the chart command exited {code}"
        except SystemExit as e:
            step.message = str(e.code if e.code else "the chart command stopped")
        except Exception as e:                                   # noqa: BLE001
            step.message = f"{type(e).__name__}: {e}"
        step.seconds = time.perf_counter() - started
        steps.append(step)
        say(f"  figure {fig['id']}: {'ok' if step.ok else 'FAILED ' + step.message}")

    if not all(s.ok for s in steps):
        return _manifest(plan, out, steps, checked=None, stopped="a figure failed")

    findings_all = [str(figures_dir / fid / "findings.json") for fid in plan.figure_ids]

    # --- the prose check, once, before anything is exported ----------------------
    checked = None
    text_products = [p for p in plan.products if p["type"] in {"article", "brief"}]
    if text_products or plan.products:
        step = Step("check", "check")
        started = time.perf_counter()
        try:
            issues = []
            if text_products:
                source = _editorial_brief(plan, text_products[0], out)
                issues += linter.check_brief(
                    source, _findings_for(plan, text_products[0], figures_dir))
            issues += _check_products(plan, figures_dir)
            errors = [i for i in issues if i.level == "error"]
            checked = {"errors": len(errors), "warnings":
                       len([i for i in issues if i.level == "warn"]),
                       "verified": len([i for i in issues if i.level == "info"]),
                       "issues": [str(i) for i in issues]}
            step.ok = not errors or force
            step.message = ("" if not errors else
                            f"{len(errors)} sentence(s) the data contradicts")
        except Exception as e:                                   # noqa: BLE001
            step.message = f"{type(e).__name__}: {e}"
        step.seconds = time.perf_counter() - started
        steps.append(step)
        if checked:
            say(f"  check: {checked['errors']} error(s), {checked['warnings']} "
                f"warning(s), {checked['verified']} verified")
        if not step.ok:
            for line in (checked or {}).get("issues", []):
                say("    " + line.replace("\n", "\n    "))
            return _manifest(plan, out, steps, checked,
                             stopped="the text contradicts the data; fix it or pass "
                                     "--force to build anyway")

    # --- products ---------------------------------------------------------------
    wanted = set(only) if only else None
    if wanted:
        # Silently producing nothing is the worst answer to a typo, or to a product
        # that was removed from the brief since the command was last used.
        missing = sorted(wanted - {p["type"] for p in plan.products})
        if missing:
            say(f"  not in this brief: {', '.join(missing)}. It asks for "
                f"{', '.join(p['type'] for p in plan.products)}.")
    for product in plan.products:
        kind = product["type"]
        if wanted and kind not in wanted:
            continue
        step = Step(kind, "product")
        started = time.perf_counter()
        target = products_dir / kind
        try:
            step.outputs = _make(plan, product, target, figures_dir, findings_all,
                                 force=force)
            step.ok = bool(step.outputs)
            if not step.ok:
                step.message = "nothing was written"
        except ImportError as e:
            # Nothing is installed that could draw this one. Say what is missing and
            # carry on with the products that do not need it.
            step.ok, step.skipped = True, True
            step.message = str(e)
        except SystemExit as e:
            step.message = f"stopped: {e.code}"
        except Exception as e:                                   # noqa: BLE001
            step.message = f"{type(e).__name__}: {e}"
        step.seconds = time.perf_counter() - started
        steps.append(step)
        state = ("skipped, " + step.message if step.skipped
                 else "ok" if step.ok else "FAILED " + step.message)
        say(f"  {kind}: {state} ({step.seconds:.1f}s)")

    return _manifest(plan, out, steps, checked)


def _make(plan, product, target, figures_dir, findings_all, force=False):
    kind = product["type"]
    target.mkdir(parents=True, exist_ok=True)

    if kind in {"article", "brief"}:
        from ..publish import report
        source = _editorial_brief(plan, product, target.parent.parent)
        result = report.build(source, _findings_for(plan, product, figures_dir),
                              target, layout="brief" if kind == "brief" else None,
                              docx=True, force=True)
        out = Path(result["out"])
        try:
            from ..publish.printing import to_pdf
            pdf, pages = to_pdf(out / "index.html", out / "report.pdf")
            print(f"    {pdf.name}: {pages} pages")
        except ImportError as e:
            print(f"    PDF skipped: {e}")
        # The one-file copy, for sending. The folder copy keeps its downloads.
        from ..publish import standalone
        dest, rep = standalone.write(out / "index.html", out / "standalone.html")
        print(f"    {dest.name}: {rep['bytes'] / 1024:.0f} KB, "
              f"{len(rep['inlined'])} file(s) inlined"
              + (f", MISSING {', '.join(rep['missing'])}" if rep["missing"] else ""))
        return sorted(out.glob("*.*"))

    if kind == "newsletter":
        from ..publish import newsletter
        issue = json.loads(Path(product["_spec_path"]).read_text(encoding="utf-8"))
        issue = _resolve_findings(issue, figures_dir, key="blocks")
        r = newsletter.build(issue, target)
        return [Path(r["html"]), Path(r["text"]), target / "subject.txt"]

    if kind == "cards":
        from ..contract import load_findings
        from ..publish.cards import render_cards
        from ..publish.visuals import contact_sheet
        chart = load_findings(figures_dir / product["figure"] / "findings.json")["charts"][0]
        paths = render_cards(chart, target,
                             sizes=tuple(product.get("sizes") or
                                         ("link", "square", "portrait")),
                             title=product.get("title"),
                             kicker=product.get("kicker", ""),
                             stat=product.get("stat"),
                             stat_label=product.get("stat_label", ""),
                             stats=product.get("stats"),
                             cta=product.get("cta", ""))
        if len(paths) > 1:
            paths.append(contact_sheet(paths, target / "_contact.png", per_row=3))
        return paths

    if kind == "carousel":
        from ..publish.visuals import contact_sheet, render_pages
        spec = json.loads(Path(product["_spec_path"]).read_text(encoding="utf-8"))
        spec = _resolve_findings(spec, figures_dir, key="pages", nested="components")
        mode = product.get("mode", spec.get("mode", "light"))
        size = product.get("size", spec.get("size", "portrait"))
        paths = render_pages(spec["pages"], target, size=size, mode=mode,
                             byline=spec.get("byline", plan.meta.get("byline", "")),
                             byline_role=spec.get("byline_role",
                                                  plan.meta.get("byline_role", "")))
        if paths:
            paths.append(contact_sheet(paths, target / "_contact.png",
                                       per_row=min(len(paths), 6)))
        return paths

    if kind == "video":
        from ..charts import animate
        from ..contract import load_findings
        chart = load_findings(figures_dir / product["figure"] / "findings.json")["charts"][0]
        frames = animate.render_frames(chart, target / "_frames",
                                       motion=product.get("motion", "reveal"),
                                       frames=int(product.get("frames", 24)),
                                       hold=int(product.get("hold", 12)))
        produced, skipped = animate.encode(target / "_frames",
                                           target / f"{product['figure']}",
                                           fps=int(product.get("fps", 12)))
        if skipped:
            print("    " + "; ".join(skipped))
        return [Path(p) for p in produced] or [frames[0]] if frames else []

    if kind == "infographic":
        from ..publish import infographic
        spec = json.loads(Path(product["_spec_path"]).read_text(encoding="utf-8"))
        for key in ("size", "sizes", "mode", "band", "accent"):
            if product.get(key) is not None:
                spec[key] = product[key]
        spec.setdefault("byline", plan.meta.get("byline", ""))
        spec.setdefault("byline_role", plan.meta.get("byline_role", ""))
        spec.setdefault("source", plan.meta.get("source", ""))
        return infographic.render_set(spec, target, _figure_index(figures_dir))

    if kind == "story":
        from ..publish import story as story_mod
        spec = json.loads(Path(product["_spec_path"]).read_text(encoding="utf-8"))
        spec.setdefault("title", plan.meta.get("title", ""))
        spec.setdefault("standfirst", plan.meta.get("standfirst", ""))
        spec.setdefault("kicker", plan.meta.get("kicker", ""))
        spec.setdefault("meta", " · ".join(
            x for x in (plan.meta.get("byline"), plan.meta.get("date")) if x))
        spec.setdefault("footer", plan.meta.get("source", ""))
        result = story_mod.build(spec, target, _figure_index(figures_dir))
        written = [result["html"]]
        if product.get("stills", True):
            try:
                written += story_mod.shoot(result["html"], target)
            except ImportError as e:
                print(f"    stills skipped: {e}")
        return written

    if kind == "slides":
        from ..publish.slides import build_pptx
        return [build_pptx(plan, product, target, _figure_index(figures_dir))]

    if kind == "preview":
        from ..publish import preview as prev
        spec = dict(product)
        if product.get("_spec_path"):
            spec.update(json.loads(
                Path(product["_spec_path"]).read_text(encoding="utf-8")))
        spec.setdefault("id", "social")
        spec.setdefault("title", plan.title)
        spec.setdefault("byline", plan.meta.get("byline", ""))
        spec.setdefault("byline_role", plan.meta.get("byline_role", ""))
        spec.setdefault("date", plan.meta.get("date", ""))
        assets = prev.collect(target.parent)
        if not assets:
            raise ValueError("nothing to preview: put `preview` after the products it "
                             "shows, such as cards, carousel, infographic, newsletter")
        r = prev.build(spec, target, assets)
        print(f"    {Path(r['html']).name}: {r['bytes'] / 1024:.0f} KB, "
              f"{', '.join(sorted(assets))}")
        return [Path(r["html"])]

    if kind == "release":
        from .. import release as rel
        rec = rel.load(product["_spec_path"])
        rel.build_all(rec, target)
        return sorted(p for p in target.rglob("*") if p.is_file())

    if kind == "page":
        from .assemble import publication_page
        return [publication_page(plan, target.parent.parent)]

    raise ValueError(f"no producer for {kind!r}")


def _figure_index(figures_dir):
    """Every figure the run produced, as the compositions and the story expect it."""
    from ..contract import load_findings
    out = {}
    for folder in sorted(p for p in Path(figures_dir).iterdir() if p.is_dir()):
        findings = folder / "findings.json"
        if not findings.exists():
            continue
        chart = load_findings(findings)["charts"][0]
        out[folder.name] = {"chart": chart, "png": folder / "chart.png",
                            "svg": folder / "chart.svg",
                            "csv": folder / "calculations.csv"}
    return out


def _resolve_findings(spec, figures_dir, *, key, nested=None):
    """Rewrite `findings: <figure id>` into a path the publisher can open."""
    def fix(block):
        if isinstance(block, dict) and block.get("findings"):
            name = str(block["findings"])
            folder = figures_dir / name
            if folder.exists():
                return dict(block, findings=str(folder))
        return block

    items = []
    for item in spec.get(key, []):
        if nested and isinstance(item, dict) and nested in item:
            item = dict(item, **{nested: [fix(c) for c in item[nested]]})
        items.append(fix(item))
    return dict(spec, **{key: items})


def _manifest(plan, out, steps, checked, stopped=""):
    manifest = {
        "title": plan.title,
        "brief": plan.path.name,
        "out": out.name,
        "figures": plan.figure_ids,
        "products": [p["type"] for p in plan.products],
        "steps": [s.as_dict() for s in steps],
        "check": checked,
        "ok": all(s.ok for s in steps) and not stopped,
        "stopped": stopped,
        "seconds": round(sum(s.seconds for s in steps), 2),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
