"""Check what the text says against what the data shows, and flag what cannot be checked.

Matching the digits in a sentence against the digits in a table catches typing errors
and nothing else. The sentence that does the damage is the one whose numbers are all
correct and whose claim is backwards: "the economy where firms most often report
outages is not the one where they least often hold credit" contains no number at all.

So the checker reads structured claims out of the prose and evaluates them against the
findings: superlatives, rankings, ranges, directions, differences in percentage points,
and statements that tie two indicators together. Anything numeric it cannot parse is
reported as needing a human, never silently passed.

    from erct.editorial import linter
    report = linter.check_brief("brief.md", ["out/loans/findings.json"])
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..contract import chart_index
from .indicators import (denominator_in_sentence, load_indicators)

MAX_WORDS = r"(?:highest|most|largest|greatest|biggest|top|maximum|most often)"
MIN_WORDS = r"(?:lowest|least|fewest|smallest|bottom|minimum|least often)"
RISE = r"(?:rose|increased|grew|climbed|went up|higher)"
FALL = r"(?:fell|declined|decreased|dropped|went down|lower)"
CAUSAL = r"\b(?:causes?|caused|causing|leads? to|drives?|driven by|because of|" \
         r"results? in|due to|explains?|owing to)\b"
TEMPLATE = [
    (r"—", "an em dash; this project's style uses a comma, a colon or a new sentence"),
    (r"\bit (?:is|'s) worth noting\b", "empty signposting"),
    (r"\bneedless to say\b", "empty signposting"),
    (r"\bcomplicates the (?:obvious )?story\b", "rhetorical filler"),
    (r"\bat the end of the day\b", "filler"),
    (r"\bnot (?:just|only) \w[\w\s]{0,30} but\b", "the not-only-but formula"),
    (r"\bis not \w[\w\s]{0,24}, (?:it|this) is\b", "the not-X-it-is-Y formula"),
    (r"\bwhat .{0,30} (?:report|say) is what .{0,30} (?:report|say)\b", "tautology"),
    (r"\bin today's (?:world|economy|landscape)\b", "generic opening"),
    (r"\bplays? a (?:crucial|vital|key) role\b", "empty emphasis"),
    (r"\b(?:very|really|extremely|incredibly) (?:important|significant|large)\b",
     "emphasis without evidence"),
]


@dataclass
class Issue:
    level: str          # error, warn, info
    kind: str
    message: str
    sentence: str = ""

    def __str__(self):
        head = f"[{self.level.upper()}] {self.kind}: {self.message}"
        return head + (f"\n        > {self.sentence}" if self.sentence else "")


@dataclass
class Evidence:
    """Every value the prose is allowed to refer to, indexed for lookup."""
    charts: dict
    values: dict = field(default_factory=dict)     # (chart, series, category) -> value
    categories: set = field(default_factory=set)
    series: set = field(default_factory=set)
    units: dict = field(default_factory=dict)
    decimals: dict = field(default_factory=dict)

    @classmethod
    def from_charts(cls, charts):
        ev = cls(charts=charts)
        for cid, c in charts.items():
            ev.units[cid] = c.get("unit", "")
            ev.decimals[cid] = c.get("decimals", 1)
            for s in c["series"]:
                ev.series.add(str(s))
            for r in c["rows"]:
                ev.categories.add(r["category"])
                for s in c["series"]:
                    v = r["values"].get(s)
                    if v is not None:
                        ev.values[(cid, str(s), r["category"])] = float(v)
        return ev

    def column(self, series_hint=None, chart_hint=None):
        """Category to value for the series the sentence is talking about."""
        best = None
        for (cid, s, cat), v in self.values.items():
            if chart_hint and cid != chart_hint:
                continue
            if series_hint and not _mentions(series_hint, s):
                continue
            key = (cid, s)
            best = best or {}
            best.setdefault(key, {})[cat] = v
        return best or {}

    PAIRED_TYPES = ("dumbbell", "slope")

    def rows(self, chart_hint=None):
        """Series to value for one category, for the charts whose two series are two
        periods of the same measure. `column` reads the other way, down one series.

        Restricted to dumbbell and slope charts on purpose. In those the gap along a
        row is the subject of the figure. In a grouped bar of three indicators the same
        arithmetic would subtract one indicator from another, which is not a difference
        anyone may quote.
        """
        out = {}
        for (cid, s, cat), v in self.values.items():
            if chart_hint and cid != chart_hint:
                continue
            if self.charts[cid].get("type") not in self.PAIRED_TYPES:
                continue
            out.setdefault((cid, cat), {})[s] = v
        return out

    def all_numbers(self):
        out = set()
        for (cid, _s, _c), v in self.values.items():
            d = self.decimals[cid]
            out.add(round(v, 6))
            out.add(round(v, d))
        cols = {}
        for (cid, s, cat), v in self.values.items():
            cols.setdefault((cid, s), {})[cat] = v
        for (cid, cat), row in self.rows().items():
            if len(row) < 2:
                continue
            d = self.decimals[cid]
            vals = list(row.values())
            for a in vals:
                for b in vals:
                    if a != b:
                        out.add(round(abs(a - b), d))
        for (cid, _s), col in cols.items():
            if len(col) < 2:
                continue
            vals = list(col.values())
            d = self.decimals[cid]
            out.add(round(max(vals) - min(vals), d))
            out.add(round(max(vals), d))
            out.add(round(min(vals), d))
            for a in vals:
                for b in vals:
                    if a != b:
                        out.add(round(abs(a - b), d))
            out.add(float(len(col)))
        out |= self.derived_numbers()
        return out

    def derived_numbers(self):
        """Numbers a figure's derivation vouches for without plotting them.

        A median over 174 economies, or the price rise in an economy a figure leaves
        out, is as checkable as a bar: it was computed from the same file by a recorded
        method. Treating it as unsupported pushed correct sentences into the error list,
        and the way to clear that error would have been to delete the sentence.
        """
        out = set()
        for chart in self.charts.values():
            d = chart.get("derivation") or {}
            for rule in d.get("rules", []):
                out |= {float(rule["count"]), float(rule["denominator"]),
                        float(rule["denominator"] - rule["count"])}
            for stat in d.get("statistics", []):
                if stat.get("value") is not None:
                    out |= {round(float(stat["value"]), 6),
                            round(float(stat["value"]), 1)}
            for row in d.get("outside_the_figures", []):
                for v in (row.get("values") or {}).values():
                    if v is not None:
                        out |= {round(float(v), 6), round(float(v), 1)}
        return out


GENERIC = {"firms", "firm", "share", "shares", "surveyed", "percent", "economy",
           "economies", "data", "survey", "surveys", "year", "years", "value",
           "values", "indicator", "indicators", "business", "environment", "three",
           "most", "recent", "round", "rounds", "with", "from", "that", "line"}


def _mentions(text, token):
    return token.lower() in text.lower()


def _label_words(label):
    return [w.lower() for w in re.findall(r"[A-Za-z]{4,}", label)
            if w.lower() not in GENERIC]


def columns(ev):
    """Every plotted column with the words a sentence might use to refer to it."""
    grouped = {}
    for (cid, s, cat), v in ev.values.items():
        grouped.setdefault((cid, s), {})[cat] = v
    out = []
    for (cid, s), col in grouped.items():
        if len(col) < 2:
            continue
        c = ev.charts[cid]
        label = " ".join([str(s), c.get("title", ""), c.get("subtitle", "")])
        out.append({"key": (cid, s), "col": col, "words": _label_words(label),
                    "decimals": ev.decimals[cid], "name": str(s) if str(s).lower()
                    not in GENERIC else c.get("title", cid)})
    return out


def _score(words, text):
    low = text.lower()
    return sum(1 for w in words if w[:4] in low)


def best_column(text, ev, exclude=()):
    ranked = sorted(((_score(c["words"], text), c) for c in columns(ev)
                     if c["key"] not in exclude), key=lambda t: -t[0])
    return ranked[0][1] if ranked and ranked[0][0] > 0 else None


def _find_entities(text, names):
    return [n for n in names if re.search(rf"\b{re.escape(n)}\b", text, re.I)]


def _find_series(text, names):
    """Series the sentence refers to, matched on the distinctive words of each name."""
    hits = []
    for n in names:
        words = [w for w in re.findall(r"[A-Za-z]{4,}", n)
                 if w.lower() not in {"firms", "with", "from", "that", "share", "surveyed"}]
        if words and all(re.search(rf"\b{re.escape(w)}", text, re.I) for w in words[:2]):
            hits.append(n)
        elif re.search(rf"\b{re.escape(n)}\b", text, re.I):
            hits.append(n)
    return hits


CLAIM_MARKS = re.compile(
    r"\{\{(?:([A-Za-z0-9_-]+)(?:@([A-Za-z0-9_,-]+))?:\s*)?(.+?)\}\}", re.S)


def sentences(body: str):
    """Sentences, with the scaffolding removed first.

    A heading that runs into the paragraph below it produces one enormous pseudo
    sentence, and a sentence that long collects enough superlatives to make the
    cross-indicator check fire on words that belong to different statements. So
    headings terminate, figure placeholders disappear, and claim markers are unwrapped
    before anything is read.
    """
    body = CLAIM_MARKS.sub(lambda m: m.group(3), body)
    body = re.sub(r"\[(?:figure|table):[^\]]+\]", " ", body)
    body = re.sub(r"^\s*#{1,6}\s+(.*?)\s*$", lambda m: m.group(1).rstrip(".") + ".",
                  body, flags=re.M)
    body = re.sub(r"^\s*[-*]\s+(.*?)\s*$", lambda m: m.group(1).rstrip(".") + ".",
                  body, flags=re.M)
    body = re.sub(r"\s+", " ", body)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", body)
    return [p.strip() for p in parts if p.strip()]


# --- Claim checks --------------------------------------------------------------------

def check_superlative_identity(sent, ev, issues):
    """Two superlatives in one sentence: does the same category really hold both ends?"""
    marks = list(re.finditer(rf"({MAX_WORDS}|{MIN_WORDS})", sent, re.I))
    if len(marks) < 2:
        return False
    spans = []
    for i, m in enumerate(marks[:2]):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(sent)
        spans.append(sent[m.end():end])
    first = best_column(spans[0], ev)
    second = best_column(spans[1], ev, exclude=(first["key"],) if first else ())
    if not first or not second:
        return False
    k1, c1 = (first["key"][0], first["name"]), first["col"]
    k2, c2 = (second["key"][0], second["name"]), second["col"]
    want_max_1 = bool(re.match(MAX_WORDS, marks[0].group(1), re.I))
    want_max_2 = bool(re.match(MAX_WORDS, marks[1].group(1), re.I))
    pick = lambda col, mx: max(col, key=col.get) if mx else min(col, key=col.get)
    e1, e2 = pick(c1, want_max_1), pick(c2, want_max_2)
    same = e1 == e2
    negated = re.search(r"\bis not\b|\bisn't\b|\bnot the\b|\brather than\b", sent, re.I)
    claimed_same = not negated
    if claimed_same != same:
        issues.append(Issue(
            "error", "contradicted by the data",
            f"the sentence says the two ends are "
            f"{'the same' if claimed_same else 'different'} economies, but on "
            f"{k1[1]!r} the {'highest' if want_max_1 else 'lowest'} is {e1} "
            f"({c1[e1]:g}) and on {k2[1]!r} the "
            f"{'highest' if want_max_2 else 'lowest'} is {e2} ({c2[e2]:g})",
            sent))
    else:
        issues.append(Issue("info", "verified",
                            f"superlative pair holds: {e1} on {k1[1]!r}, {e2} on {k2[1]!r}",
                            sent))
    return True


def check_superlative_entity(sent, ev, issues):
    """`Economy C has the lowest share of ...` against the column it names."""
    m = re.search(rf"\b({'|'.join(re.escape(c) for c in sorted(ev.categories, key=len, reverse=True))})\b"
                  rf"[^.]{{0,40}}?\b(?:has|reports|shows|records)\b[^.]{{0,20}}?"
                  rf"\bthe ({MAX_WORDS}|{MIN_WORDS})\b", sent, re.I) if ev.categories else None
    if not m:
        return False
    if len(re.findall(rf"({MAX_WORDS}|{MIN_WORDS})", sent, re.I)) > 1:
        return False        # two superlatives: the identity check owns this sentence
    entity, word = m.group(1), m.group(2)
    want_max = bool(re.match(MAX_WORDS, word, re.I))
    # Only judge the claim if the sentence actually names an indicator. Falling back to
    # "whichever column came first" would invent the subject and then grade it.
    target = best_column(sent[m.end(2):] or sent, ev)
    if not target:
        issues.append(Issue("warn", "needs a human",
                            f"{entity} is called the {word}, but the sentence does not "
                            f"name an indicator the checker can match", sent))
        return True
    col = target["col"]
    winner = max(col, key=col.get) if want_max else min(col, key=col.get)
    if winner.lower() == entity.lower():
        issues.append(Issue("info", "verified",
                            f"{entity} is indeed the {word} on {target['name']!r}", sent))
    else:
        issues.append(Issue("error", "contradicted by the data",
                            f"the sentence calls {entity} the {word} on "
                            f"{target['name']!r}, but that is {winner} "
                            f"({col[winner]:g})", sent))
    return True


def check_range(sent, ev, issues):
    """`runs from 32 percent to 48 percent` against the column's own minimum and maximum."""
    m = re.search(r"\b(?:from|between)\s+([\d.]+)\s*(?:percent|%)?\s*(?:to|and)\s+"
                  r"([\d.]+)\s*(?:percent|%)", sent, re.I)
    if not m:
        return False
    lo, hi = sorted(float(x) for x in m.groups())
    for s in _find_series(sent, ev.series) or list(ev.series):
        for key, col in ev.column(series_hint=s).items():
            if len(col) < 2:
                continue
            d = ev.decimals[key[0]]
            if round(min(col.values()), d) == round(lo, d) and \
               round(max(col.values()), d) == round(hi, d):
                issues.append(Issue("info", "verified",
                                    f"range {lo:g} to {hi:g} matches {key[1]!r}", sent))
                return True
    for (cid, cat), row in ev.rows().items():
        if len(row) < 2:
            continue
        d = ev.decimals[cid]
        if round(min(row.values()), d) == round(lo, d) and \
           round(max(row.values()), d) == round(hi, d):
            issues.append(Issue("info", "verified",
                                f"range {lo:g} to {hi:g} matches {cat!r} across the "
                                f"two periods", sent))
            return True
    issues.append(Issue("warn", "unverified claim",
                        f"the range {lo:g} to {hi:g} does not match the minimum and "
                        f"maximum of any single series, or of any one category across "
                        f"two periods, in the findings", sent))
    return True


UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
         "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
         "nineteen": 19}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        "seventy": 70, "eighty": 80, "ninety": 90}
NUMBER_WORD = (r"(?:(?:" + "|".join(TENS) + r")(?:[-\s](?:" + "|".join(UNITS) + r"))?"
               r"|" + "|".join(UNITS) + r")")


def word_number(text):
    """`twenty-seven` is 27, not 7. Compound words are read whole or not at all."""
    t = text.lower().strip().replace("–", "-")
    if t in UNITS:
        return float(UNITS[t])
    parts = re.split(r"[-\s]+", t)
    if parts and parts[0] in TENS:
        total = TENS[parts[0]]
        if len(parts) == 2 and parts[1] in UNITS:
            total += UNITS[parts[1]]
        elif len(parts) > 1:
            return None
        return float(total)
    return None


def check_gap(sent, ev, issues):
    """`sixteen percentage points separate` and `a gap of 16 percentage points`."""
    m = re.search(r"\b(\d+(?:\.\d+)?|" + NUMBER_WORD + r")\s+percentage points\b",
                  sent, re.I)
    if not m:
        return False
    raw = m.group(1).lower()
    gap = word_number(raw)
    if gap is None:
        try:
            gap = float(raw)
        except ValueError:
            return False
    for key, col in ev.column().items():
        if len(col) < 2:
            continue
        d = ev.decimals[key[0]]
        spread = round(max(col.values()) - min(col.values()), d)
        pairs = {round(abs(a - b), d) for a in col.values() for b in col.values()}
        if round(gap, d) == spread or round(gap, d) in pairs:
            issues.append(Issue("info", "verified",
                                f"{gap:g} percentage points matches a difference in "
                                f"{key[1]!r}", sent))
            return True
    for (cid, cat), row in ev.rows().items():
        if len(row) < 2:
            continue
        d = ev.decimals[cid]
        pairs = {round(abs(a - b), d) for a in row.values() for b in row.values()}
        if round(gap, d) in pairs:
            issues.append(Issue("info", "verified",
                                f"{gap:g} percentage points matches the change in "
                                f"{cat!r}", sent))
            return True
    issues.append(Issue("error", "contradicted by the data",
                        f"{gap:g} percentage points does not match any difference "
                        f"between two values in the findings", sent))
    return True


MULTIPLES = {"twice": 2.0, "double": 2.0, "triple": 3.0, "three times": 3.0,
             "four times": 4.0, "five times": 5.0, "half": 0.5}


def check_ratio(sent, ev, issues):
    """`twice as likely` and `1.8 times higher` against the ratio of two values."""
    m = re.search(r"\b(twice|double|triple|three times|four times|five times|half|"
                  r"[\d.]+\s*times)\b[^.]{0,40}?"
                  r"(?:as |more |higher|greater|likely|as many|as high)", sent, re.I)
    if not m:
        return False
    raw = m.group(1).lower().strip()
    want = MULTIPLES.get(raw)
    if want is None:
        want = float(re.sub(r"[^\d.]", "", raw) or 0)
    if not want:
        return False
    for c in columns(ev):
        vals = [v for v in c["col"].values() if v]
        for a in vals:
            for b in vals:
                if a and abs(b / a - want) < 0.06 * want:
                    issues.append(Issue("info", "verified",
                                        f"a ratio of {want:g} holds between two values "
                                        f"in {c['name']!r} ({b:g} and {a:g})", sent))
                    return True
    issues.append(Issue("error", "contradicted by the data",
                        f"no two values in the findings stand in a ratio of {want:g}",
                        sent))
    return True


def check_relative_vs_pp(sent, ev, issues):
    """`16 percent higher` where the data says 16 percentage points.

    The casebook case: 32 percent against 16 percent is 16 percentage points, or twice
    the share. It is not "16 percent higher"; that would be 18.6 against 16.
    """
    m = re.search(r"\b([\d.]+)\s*(?:percent|%)\s*(?:higher|more|greater|lower|less|"
                  r"below|above)\b", sent, re.I)
    if not m:
        return False
    n = float(m.group(1))
    # A number plotted for a category the sentence names is that category's value, not
    # a coincidental difference elsewhere. Without this, "2.4 percent above their 2021
    # level in China" gets matched to an unrelated pair whose difference rounds to 2.4
    # and a correct sentence is reported as a unit error. The category has to be named:
    # "women-led firms are 16 percent more likely" is still wrong when 16 is the value
    # plotted for men-led firms.
    for (cid, _s, cat), v in ev.values.items():
        if abs(round(v, ev.decimals[cid]) - n) < 0.051 and _mentions(sent, str(cat)):
            issues.append(Issue("info", "verified",
                                f"{n:g} is the value plotted for {cat}", sent))
            return True
    for c in columns(ev):
        vals = [v for v in c["col"].values() if v is not None]
        d = c["decimals"]
        for a in vals:
            for b in vals:
                if a == b or not a:
                    continue
                gap_pp = round(abs(b - a), d)
                rel = abs(b - a) / a * 100
                if abs(gap_pp - n) < 0.051 and abs(rel - n) > 1.0:
                    issues.append(Issue(
                        "error", "unit",
                        f"{n:g} is the difference in percentage points between "
                        f"{a:g} and {b:g}; as a relative change it is "
                        f"{rel:.0f} percent, so 'percent higher' misstates it",
                        sent))
                    return True
                if abs(rel - n) < 1.0:
                    issues.append(Issue("info", "verified",
                                        f"{n:g} percent relative difference holds "
                                        f"between {a:g} and {b:g}", sent))
                    return True
    # A figure does not have to plot a value for the value to be accounted for. The
    # price rise in an economy a chart leaves out is in the derivation, with the
    # column it came from, and sending it to a person would be asking for a second
    # look at something already recorded.
    if any(abs(n - k) < 0.051 for k in ev.derived_numbers()):
        issues.append(Issue("info", "verified",
                            f"{n:g} is a value the figure's derivation records",
                            sent))
        return True
    issues.append(Issue("warn", "needs a human",
                        f"a relative difference of {n:g} percent that the checker "
                        f"could not match to two values", sent))
    return True


def check_denominator(sent, ev, issues, registry):
    """A share of investment described as a share of firms, and the reverse."""
    if not registry:
        return False
    said = denominator_in_sentence(sent)
    if not said:
        return False
    for cid, chart in ev.charts.items():
        ind = registry.get(chart.get("indicator") or "")
        if not ind or not ind["denominator"]:
            continue
        values = {round(v, ev.decimals[cid]) for (c, _s, _cat), v in ev.values.items()
                  if c == cid}
        used = [float(x) for x in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)\s*"
                                             r"(?:percent|%)", sent, re.I)]
        if not any(any(abs(u - v) < 0.051 for v in values) for u in used):
            continue
        if said != ind["denominator"]:
            issues.append(Issue(
                "error", "denominator",
                f"the figure belongs to {ind['id']}, which is a share of "
                f"{ind['denominator']} ({ind['en_paraphrase']}), but the sentence "
                f"makes it a share of {said}", sent))
            return True
        issues.append(Issue("info", "verified",
                            f"denominator matches {ind['id']}: a share of "
                            f"{ind['denominator']}", sent))
        return True
    return False


def check_counts(sent, ev, issues):
    """`155 of those 174 economies`, against a figure's own derivation."""
    from ._counts import check as run
    return run(sent, ev, issues, Issue)


def check_direction(sent, ev, issues):
    """`rose between 2019 and 2025`, and `fell in sixteen and rose in one`."""
    from ._direction import check as run
    return run(sent, ev, issues, Issue, _find_series, word_number)


def check_numbers(sent, ev, issues, known):
    """Every number in the sentence must be one the findings can produce."""
    for raw in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:percent|%|percentage points)",
                          sent, re.I):
        v = float(raw)
        if not any(abs(v - k) < 0.051 for k in known):
            issues.append(Issue("error", "number not in the findings",
                                f"{v:g} does not appear in any verified value or "
                                f"difference", sent))


def check_style(sent, issues):
    for pattern, why in TEMPLATE:
        if re.search(pattern, sent, re.I):
            issues.append(Issue("warn", "editorial", why, sent))
    if re.search(CAUSAL, sent, re.I) and not re.search(
            r"\bnothing here\b|\bdoes not (?:show|establish)\b|\bno evidence\b|"
            r"\bcannot\b|\bwithout\b", sent, re.I):
        issues.append(Issue("warn", "causal wording",
                            "causal verb in a sentence about survey estimates", sent))


def check_percent_usage(sent, issues):
    """A difference between two percentages is percentage points, not percent."""
    if re.search(r"\b(?:gap|difference|separate[sd]?|spread)\b[^.]{0,40}?\b\d+(?:\.\d+)?\s*"
                 r"(?:percent|%)(?!\s*age)", sent, re.I):
        issues.append(Issue("error", "unit",
                            "a difference between two shares is measured in percentage "
                            "points, not percent", sent))


# --- Entry point ----------------------------------------------------------------------

def check_text(body: str, charts: dict, registry: dict | None = None) -> list[Issue]:
    ev = Evidence.from_charts(charts)
    known = ev.all_numbers()
    registry = load_indicators() if registry is None else registry
    issues: list[Issue] = []
    for sent in sentences(body):
        check_style(sent, issues)
        check_percent_usage(sent, issues)
        claimed = check_denominator(sent, ev, issues, registry)
        for check in (check_superlative_identity, check_superlative_entity,
                      check_range, check_gap, check_ratio, check_relative_vs_pp,
                      check_direction, check_counts):
            claimed = check(sent, ev, issues) or claimed
        check_numbers(sent, ev, issues, known)
        if not claimed and re.search(r"\d", sent) and re.search(
                rf"{MAX_WORDS}|{MIN_WORDS}|\bthan\b|\bcompared\b", sent, re.I):
            issues.append(Issue("warn", "needs a human",
                                "a comparative claim the checker could not evaluate "
                                "automatically", sent))
    return issues


def check_brief(brief_path, findings_files) -> list[Issue]:
    from ..publish.report import parse_brief
    meta, body = parse_brief(Path(brief_path))
    charts, _ = chart_index(findings_files)
    front = " ".join(str(meta.get(k, "")) for k in
                     ("title", "standfirst", "deck", "abstract"))
    return check_text(front + "\n\n" + body, charts)


def summarise(issues):
    counts = {"error": 0, "warn": 0, "info": 0}
    for i in issues:
        counts[i.level] += 1
    return counts
