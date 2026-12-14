"""The written material for a data release.

Each product does one job. The brief records what was published and what a panel makes
possible. The carousel moves from the release, to where it reaches, to what it is for,
to how to get it; the count appears once, on the page whose job is the count. The
outreach plan is a plan, not a restatement of the brief.

Everything here is derived from the release record. There are no survey estimates in a
release notice, so nothing below says anything about finance, productivity or firm
performance.
"""

from __future__ import annotations

BYLINE = "Hanyu Wang"
BYLINE_ROLE = "Research, Data and Communications"
INDEPENDENCE = ("Independently produced. Not a World Bank publication and not endorsed "
                "by the World Bank Group.")

PANEL_DEFINITION = ("A panel follows the same establishments from one survey round to "
                    "the next, so a change can be measured within a firm rather than "
                    "between two samples.")


def _examples(rec, n=3):
    """A few economy names, to put a reader somewhere rather than nowhere."""
    names = [e["name"] for e in rec["economies"]]
    picks = [names[0], names[len(names) // 2], names[-1]]
    picks = picks[:n]
    return ", ".join(picks[:-1]) + " and " + picks[-1] if len(picks) > 1 else picks[0]


def _region_phrase(named):
    ordered = sorted(named.items(), key=lambda kv: -kv[1])
    biggest, count = ordered[0]
    return f"{count} of them in {biggest}"


def brief_markdown(rec, regions, named, month, source_line) -> str:
    spread = ", ".join(f"{k} {v}" for k, v in
                       sorted(named.items(), key=lambda kv: -kv[1]))
    return f"""---
title: {rec['count']} Enterprise Surveys panel datasets published in {month}
standfirst: The release covers {rec['count']} economies, {_region_phrase(named)}. Panel
  files follow the same establishments across rounds, which is what makes a within-firm
  comparison possible.
kicker: Data release
byline: {BYLINE}
date: {month}
layout: editorial
language: en
tags: Data release, Enterprise Surveys, Panel data
methodology: This note records a release. It reports no survey estimates. Eligibility,
  stratification and weights are set by the survey methodology and are documented with
  each dataset.
---

{rec['count']} {rec['survey_type']} {rec['dataset_type']} are now available,
covering {_examples(rec)} among others. The source page gives the month, {month}, and
no day.

{PANEL_DEFINITION} For most questions that matter to a policy team, that distinction
decides what the data can answer: whether firms that reported a constraint in one round
still report it in the next, and which ones changed.

[figure:release_coverage]

The economies sit in {len(named)} UN regions: {spread}. These counts describe one
release. An economy absent from it may hold Enterprise Surveys data from earlier rounds,
and the number of datasets in a region says nothing about how thoroughly that region is
covered.

[figure:release_regions]

## Before using the files

Read the documentation that ships with each dataset first. It carries the eligible
universe, the stratification, the weight to use and the codes for missing and refused
answers. Those four decisions determine every estimate that follows, and they are not
the same across economies or rounds.

Panel comparisons add one more: establishments enter and leave a panel between rounds,
so check how the file treats attrition before reading a change as a change.

## Getting the data

The release notice lists the economies. The data portal holds the indicators and the
custom query tool. The microdata library holds the files themselves, with their
documentation, under the access conditions stated there. All three are linked below.
"""


def linkedin_text(rec, named, month, source_url) -> str:
    return (f"{rec['count']} Enterprise Surveys panel datasets were published in "
            f"{month}, covering {_examples(rec)} among others.\n\n"
            f"{PANEL_DEFINITION}\n\n"
            f"Worth knowing before you open the files: the documentation sets the "
            f"eligible universe, the weight and the missing codes, and panels differ "
            f"from one another in how they treat establishments that drop out between "
            f"rounds.\n\n"
            f"Release notice and economy list: {source_url}")


def newsletter_fields(rec, month, source_url) -> dict:
    return {
        "subject": f"{rec['count']} Enterprise Surveys panel datasets, {month}",
        "header": "Enterprise research update",
        "strapline": f"Data release, {month}",
        "cta": "Open the release notice",
        "cta_url": source_url,
        "footer": "A sample issue produced for a portfolio. No list exists and nothing "
                  "was sent.",
    }


def outreach_plan(rec, named, month, source_url) -> str:
    return f"""# Outreach plan, {month} release

**What this is for.** A release notice does not travel on its own. The aim is that
researchers download the panel files, that policy teams in the {rec['count']} economies
know their own data is there, and that regional partners pass on a line they did not
have to rewrite.

**Audiences.**

- Researchers already working on firm dynamics. They need the microdata, the panel
  documentation and a citation. They do not need an explanation of what a panel is.
- Policy teams in the covered economies. They need to know their economy is in the
  release and what a second round makes answerable that one round did not.
- Regional partners and business associations. They need one accurate sentence and a
  link, in a form they can forward.

**Sequence.**

1. Publish the brief with the coverage map and the metadata download.
2. Post the notice with the coverage card. Link to the official notice, not to the post.
3. Send the newsletter to the research list with the economy list in full, since the
   recipient's own economy is the only part most readers look for.
4. Brief regional partners individually with the subset that concerns them. Africa is
   the largest group in this release, so that briefing goes first.
5. After four weeks, look at which economies drew attention and which did not, and
   write that down before planning the next release.

**Ownership.** Communications drafts and schedules. The survey team clears anything
said about methodology. Partners publish under their own names.

**Measurement.** Downloads of the metadata file, referrals from partner channels, and
research that later cites the released datasets. No targets until a baseline exists.
Reach and use are counted separately.

**Out of scope.** Nothing here sends mail, posts anything or contacts a partner. The
plan is a plan.
"""


def carousel_pages(rec, named, month, map_png, source_url, accessed) -> list[dict]:
    """Four pages, four jobs: what was published, where it reaches, what it is for,
    how to get it. The count appears once."""
    biggest, biggest_n = sorted(named.items(), key=lambda kv: -kv[1])[0]
    return [
        {   # the release itself
            "components": [{
                "type": "cover", "kicker": "Data release",
                "headline": f"{rec['count']} panel datasets,<br><em>{month}</em>",
                "standfirst": f"{rec['survey_type']}. The source gives the month and "
                              f"no day, so neither does this."}],
            "wash": True, "justify": "flex-end",
            "footer_left": INDEPENDENCE, "footer_right": ""},
        {   # where it reaches
            "components": [{
                "type": "geo_release", "text": f"{len(named)} regions, "
                                               f"{biggest_n} of them in {biggest}",
                "image": map_png,
                "qualifier": f"{_examples(rec)} are among them. An economy not marked "
                             f"may still hold data from earlier rounds."}],
            "justify": "center",
            "footer_left": f"Source: Enterprise Surveys Data Updates, "
                           f"accessed {accessed}. Made with Natural Earth.",
            "footer_right": BYLINE},
        {   # what a panel is for
            "components": [{
                "type": "lead_finding", "kicker": "Why a panel",
                "text": "The same firms, twice.",
                "qualifier": PANEL_DEFINITION + " Attrition between rounds is the first "
                             "thing to check in the documentation."}],
            "justify": "center", "align": "left",
            "footer_left": "", "footer_right": BYLINE},
        {   # how to get it
            "components": [{
                "type": "method_source", "kicker": "Where to go",
                "items": [("Release notice", "the economy list, in full"),
                          ("Data portal", "indicators and custom queries"),
                          ("Microdata library", "the files and their documentation"),
                          ("Read first", "eligible universe, weight, missing codes")],
                "note": source_url}],
            "justify": "center",
            "footer_left": INDEPENDENCE, "footer_right": BYLINE},
    ]


def link_card_page(rec, named, month, source_line) -> dict:
    biggest, biggest_n = sorted(named.items(), key=lambda kv: -kv[1])[0]
    return {
        "components": [{
            "type": "comparison", "kicker": f"Data release, {month}",
            "text": "Enterprise Surveys panel datasets",
            "items": [{"value": str(rec["count"]), "label": "economies"},
                      {"value": str(len(named)), "label": "UN regions", "muted": True},
                      {"value": str(biggest_n), "label": f"in {biggest}", "muted": True}],
            "qualifier": "A count of released datasets, not a measure of survey "
                         "coverage."}],
        "footer_left": source_line, "footer_right": BYLINE}
