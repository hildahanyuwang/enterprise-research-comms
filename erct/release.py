"""One data release, turned into everything a communications team would publish.

A release record is a small, checkable thing: a title, a month, a survey type, a list
of economies with their codes, a source URL and an access date. Everything in this
module is derived from that record and nothing else. There are no survey estimates
here, so nothing produced can say anything about productivity, finance or firm
performance, and the portal says so in as many words.

    from erct import release
    rec = release.load("assets/releases/wbes_2026_12_formal_panel.json")
    release.build_all(rec, "out/release")

Produces: the portal page, a publication-style release brief, a dark social carousel, a
LinkedIn preview, a newsletter preview, an outreach plan, the coverage maps and the
release metadata as JSON and CSV.
"""

from __future__ import annotations

import csv
import html
import io
import json
from datetime import datetime
from pathlib import Path

from jinja2 import Template

from . import palette as P
from .charts import geo
from . import release_editorial as ed
from .publish import visuals

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
SCHEMA = "erct-release/1"

BYLINE = ed.BYLINE
BYLINE_ROLE = ed.BYLINE_ROLE
INDEPENDENCE = ed.INDEPENDENCE

# Region labels come from the basemap's own UN region field, so a grouping is never
# invented here.
UNCLASSIFIED = "Not classified in the basemap"
REGION_FIELD = "REGION_UN"
SUBREGION_FIELD = "SUBREGION"


def load(path) -> dict:
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    if rec.get("schema") != SCHEMA:
        raise ValueError(f"{path} is not an {SCHEMA} record")
    return rec


def regions_of(rec) -> dict:
    """Count the release's economies by UN region, read from the basemap attributes.

    Economies with no polygon at 110m carry their region on the locator point, taken
    from the same source, so the regional count covers every economy in the release and
    no pseudo-region appears in a chart.
    """
    gdf = geo.load_basemap()
    by_code = {}
    for _, row in gdf.iterrows():
        pair = (row.get(REGION_FIELD), row.get(SUBREGION_FIELD))
        for key in (row.get("ADM0_A3"), row.get("ISO_A3")):
            if key and key != "-99":
                by_code.setdefault(key, pair)
    for code, pt in geo.load_locators().items():
        if pt.get("region"):
            by_code.setdefault(code, (pt["region"], pt.get("subregion")))
    counts, subs, unknown = {}, {}, []
    for e in rec["economies"]:
        hit = by_code.get(e["iso3"])
        if not hit:
            unknown.append(e["name"])
            counts[UNCLASSIFIED] = counts.get(UNCLASSIFIED, 0) + 1
            continue
        counts[hit[0]] = counts.get(hit[0], 0) + 1
        subs.setdefault(hit[0], {})
        subs[hit[0]][hit[1]] = subs[hit[0]].get(hit[1], 0) + 1
    return {"by_region": counts, "by_subregion": subs, "unresolved": unknown}


def named_regions(regions) -> dict:
    """UN regions only. The basemap cannot classify every economy, and an economy it
    cannot place must not be counted as a region of its own in the prose."""
    return {k: v for k, v in regions["by_region"].items() if k != UNCLASSIFIED}


def source_line(rec) -> str:
    return (f"Source: {rec['source_title']}, {rec['source_url']} "
            f"(accessed {rec['accessed']})")


def coverage_chart(rec) -> dict:
    return {
        "id": "release_coverage", "type": "release_map",
        "title": f"{rec['count']} economies in the {month_label(rec)} "
                 f"{rec['survey_type']} {rec['dataset_type']} release",
        "subtitle": "Membership of one release. Not a measure of survey coverage.",
        "unit": "", "decimals": 0, "category_label": "Economy",
        "series": ["in_release"], "highlight": None,
        "rows": [{"category": e["iso3"], "values": {"in_release": 1}}
                 for e in rec["economies"]],
        "footer": [source_line(rec), rec["coverage_note"]],
    }


def region_chart(rec, counts) -> dict:
    rows = [{"category": k, "values": {"Economies in the release": v}}
            for k, v in sorted(counts.items(), key=lambda kv: -kv[1])]
    return {
        "id": "release_regions", "type": "barh",
        "title": "Where the released panel datasets are",
        "subtitle": f"Economies in the {month_label(rec)} release, by UN region",
        "unit": "", "decimals": 0, "category_label": "Region",
        "series": ["Economies in the release"], "highlight": None,
        "labels": "all", "rows": rows,
        "footer": [source_line(rec),
                   "Regions are the UN regions recorded in the Natural Earth basemap.",
                   "A count of datasets is not a measure of survey coverage."],
    }


def month_label(rec) -> str:
    y, m = rec["release_date"].split("-")
    return f"{datetime(int(y), int(m), 1):%B %Y}"


def write_metadata(rec, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    (out / "release_metadata.json").write_text(
        json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["release_id", "release_date", "date_precision", "survey_type",
                "dataset_type", "economy", "iso3", "source_url", "accessed"])
    for e in rec["economies"]:
        w.writerow([rec["release_id"], rec["release_date"], rec["date_precision"],
                    rec["survey_type"], rec["dataset_type"], e["name"], e["iso3"],
                    rec["source_url"], rec["accessed"]])
    (out / "release_economies.csv").write_text(buf.getvalue(), encoding="utf-8-sig")
    return [out / "release_metadata.json", out / "release_economies.csv"]


# --- Editorial products ---------------------------------------------------------------

def build_all(rec, out_dir, *, with_assets=True):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    regions = regions_of(rec)

    cov = coverage_chart(rec)
    reg = region_chart(rec, regions["by_region"])

    from .charts import static
    map_png, map_svg, geo_report = geo.render(cov, out / "map_light", width=8.4)
    dark_png, dark_svg, _ = geo.render(cov, out / "map_dark", width=8.4, mode="dark")
    # A carousel page supplies its own heading, legend and source line, so the figure
    # that goes inside it is drawn bare. Repeating them is what makes a card unreadable.
    bare = dict(cov, title="", subtitle="", footer=[], attribution=False)
    bare_png, _, _ = geo.render(bare, out / "map_card", width=8.4, mode="dark",
                                region="fit")
    reg_png, reg_svg = static.render(reg, out / "regions", width=7.2)
    (out / "geography_report.json").write_text(
        json.dumps(geo_report, indent=2, ensure_ascii=False), encoding="utf-8")

    named = named_regions(regions)
    month = month_label(rec)
    files = write_metadata(rec, out)
    (out / "release_brief.md").write_text(
        ed.brief_markdown(rec, regions, named, month, source_line(rec)), encoding="utf-8")
    (out / "linkedin_post.txt").write_text(
        ed.linkedin_text(rec, named, month, rec["source_url"]), encoding="utf-8")
    (out / "outreach_plan.md").write_text(
        ed.outreach_plan(rec, named, month, rec["source_url"]), encoding="utf-8")
    (out / "newsletter.json").write_text(
        json.dumps(ed.newsletter_fields(rec, month, rec["source_url"]), indent=2,
                   ensure_ascii=False), encoding="utf-8")

    cards = []
    if with_assets:
        pages = ed.carousel_pages(rec, named, month, bare_png,
                                  rec["source_url"], rec["accessed"])
        cards = visuals.render_pages(pages, out / "carousel", size="portrait",
                                     mode="dark", byline=BYLINE,
                                     byline_role=BYLINE_ROLE, prefix="carousel")
        visuals.contact_sheet(cards, out / "carousel" / "_contact_sheet.png",
                              per_row=4, scale=0.3, background=P.MIDNIGHT)
        link = visuals.render_pages(
            [ed.link_card_page(rec, named, month, source_line(rec))],
            out / "carousel", size="landscape", mode="dark", byline=BYLINE,
            byline_role=BYLINE_ROLE, prefix="link_card")
        cards += link

    portal = build_portal(rec, regions, out, map_svg=map_svg, region_png=reg_png,
                          cards=cards)
    return {"out": out, "portal": portal, "regions": regions,
            "geography": geo_report, "cards": [str(c) for c in cards],
            "files": sorted(p.name for p in out.iterdir())}


def build_portal(rec, regions, out: Path, *, map_svg=None, region_png=None, cards=()):
    gj = geo.export_geojson()
    in_release = {e["iso3"]: e["name"] for e in rec["economies"]}
    rows = sorted(rec["economies"], key=lambda e: e["name"])
    gdf = geo.load_basemap()
    region_of, sub_of = {}, {}
    for _, row in gdf.iterrows():
        for key in (row.get("ADM0_A3"), row.get("ISO_A3")):
            if key and key != "-99":
                region_of.setdefault(key, row[REGION_FIELD])
                sub_of.setdefault(key, row[SUBREGION_FIELD])
    for e in rows:
        e["region"] = region_of.get(e["iso3"], "")
        e["subregion"] = sub_of.get(e["iso3"], "")

    tpl = Template((TEMPLATES / "release_portal.html").read_text(encoding="utf-8"))
    page = tpl.render(
        tokens=P.css_variables("light"),
        rec=rec, rows=rows, regions=regions, month=month_label(rec),
        named=named_regions(regions), unresolved=regions["unresolved"],
        locator_names=[p["name"] for code, p in geo.load_locators().items()
                       if code in {e["iso3"] for e in rec["economies"]}],
        byline=BYLINE, byline_role=BYLINE_ROLE, independence=INDEPENDENCE,
        attribution=geo.ATTRIBUTION,
        geojson=json.dumps(gj, ensure_ascii=False),
        in_release=json.dumps(in_release, ensure_ascii=False),
        region_png=("release_regions.png" if region_png else ""),
        cards=[Path(c).name for c in cards],
        generated=datetime.now().strftime("%d %B %Y"),
    )
    (out / "index.html").write_text(page, encoding="utf-8")
    if region_png:
        import shutil
        shutil.copy(region_png, out / "release_regions.png")
    return out / "index.html"
