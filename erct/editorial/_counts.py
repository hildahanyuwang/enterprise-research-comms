"""Claims that count things.

"Inflation was lower in 2024 than in 2022 in 155 of those 174 economies" is a claim
about two integers and a population. None of the other checks sees it: the numbers are
not followed by a percent sign, so the number check skips them, and there is no
superlative, range or direction to evaluate. It passed as unverifiable, which is how a
count could have been wrong without anything noticing.

A count is checkable when the figure it rests on plots counts and carries a derivation:
the predicate applied, the columns it read, the denominator, and the economies that
satisfied it. Then "155 of 174" is not taken on trust; it is compared with a number
that was produced by running the predicate over the source rows.

Three things get checked, in order of how badly each would mislead:

    denominator   the population the claim counts within
    count         the number said to satisfy the statement
    containment   a count may not exceed its denominator
"""

from __future__ import annotations

import re

# "155 of those 174 economies", "in 87 of them", "174 of 174", "all 174"
OF_PAIR = re.compile(
    r"\b(\d{1,6})\s+(?:of|out of)\s+(?:those\s+|the\s+|these\s+)?(\d{1,6})\b", re.I)
# The lookahead keeps "in 155 of those 174 economies" out of this pattern; without it
# the sentence yields the same count twice, once with a denominator and once without.
BARE_OF = re.compile(
    r"\b(?:in|for)\s+(\d{1,6})\s+of\s+(?:them|these|those)\b(?!\s+\d)", re.I)
ALL_OF = re.compile(r"\b(?:all|every one of)\s+(?:the\s+)?(\d{1,6})\b", re.I)
NONE_OF = re.compile(r"\b(?:in\s+)?none\s+of\s+(?:the\s+)?(\d{1,6})\b", re.I)


def derivations(ev):
    """Every count a figure's derivation vouches for, with where it came from."""
    out = []
    for cid, chart in ev.charts.items():
        d = chart.get("derivation")
        if not d:
            continue
        for rule in d.get("rules", []):
            out.append({
                "chart": cid, "id": rule.get("id", ""),
                "statement": rule.get("statement", ""),
                "count": int(rule["count"]), "denominator": int(rule["denominator"]),
                "predicate": rule.get("predicate", ""),
                "columns": rule.get("columns", []),
                "computed_here": bool(d.get("computed_here")),
                "source_file": d.get("source_file", ""),
                "inclusion": d.get("inclusion", ""),
            })
    return out


def plotted_counts(ev):
    """Counts a figure plots, for a chart whose values are counts rather than shares."""
    out = []
    for cid, chart in ev.charts.items():
        if str(chart.get("unit", "")).strip() in {"%", "percent"}:
            continue
        for row in chart["rows"]:
            for series, v in row["values"].items():
                if v is not None and float(v).is_integer():
                    out.append({"chart": cid, "category": row["category"],
                                "series": series, "count": int(v)})
    return out


# A card label reads as its number followed by what the number counts: "155 economies
# where inflation was lower". The denominator is elsewhere on the card, so the pair is
# half stated, and the count is still checkable.
LEADING = re.compile(r"^(\d{1,6})\s+(?=[A-Za-z])")


def in_digits(sent):
    """The sentence with its number words written as numerals.

    "Five of the 174" is the same claim as "5 of 174" and was going unchecked, because
    the patterns below read digits only. Editorial style spells small numbers out, so
    the counts most likely to be written in words are the ones a checker most needs.
    """
    from .linter import word_number

    def one(m):
        n = word_number(m.group(0))
        return f"{int(n)}" if n is not None and float(n).is_integer() else m.group(0)
    return re.sub(r"\b[A-Za-z]+(?:-[A-Za-z]+)?\b", one, sent)


def stated(sent):
    """Count and denominator pairs the sentence asserts."""
    raw, sent = sent, in_digits(sent)
    pairs = []
    # Read from the sentence as written. A card label begins with its numeral; prose
    # beginning "Three years of coverage" begins with a word, and treating that word
    # as a count is how a sentence about journalism became a sentence about economies.
    lead = LEADING.match(raw)
    if lead and not OF_PAIR.match(sent):
        pairs.append((int(lead.group(1)), None))
    for m in OF_PAIR.finditer(sent):
        pairs.append((int(m.group(1)), int(m.group(2))))
    for m in BARE_OF.finditer(sent):
        pairs.append((int(m.group(1)), None))
    for m in ALL_OF.finditer(sent):
        pairs.append((int(m.group(1)), int(m.group(1))))
    for m in NONE_OF.finditer(sent):
        pairs.append((0, int(m.group(1))))
    return pairs


def populations(ev):
    """Group sizes a sentence may legitimately count within, besides a derivation's.

    "Ten of the seventeen were below 3 percent" counts inside a figure of seventeen
    rows. The derivation knows nothing about that group, and reporting its denominator
    as wrong would be the checker mistaking the one population it can see for the only
    one there is.
    """
    sizes = set()
    for chart in ev.charts.values():
        sizes.add(len(chart["rows"]))
        total = chart.get("total")
        if total is not None and float(total).is_integer():
            sizes.add(int(total))
    return sizes


def _known(ev):
    """The counts, denominators and remainders the figures here can account for."""
    rules = derivations(ev)
    plotted = plotted_counts(ev)
    denominators = {r["denominator"] for r in rules}
    counts = {r["count"] for r in rules} | {p["count"] for p in plotted} | denominators
    # "In none of the 174" is a claim about the complement of a rule. The count it
    # states is zero, and zero appears in no figure; what vouches for it is that some
    # rule held for all 174.
    complements = {r["denominator"] - r["count"]: r for r in rules}
    return rules, counts, denominators, complements


def resolves(sent, ev):
    """True when every count this sentence states can be settled against a derivation.

    The direction checker asks this before sending a sentence to a person. A count it
    cannot see in any figure used to be unverifiable; now it may be verifiable by a
    different route, and two verdicts on one sentence read as doubt about both.
    """
    pairs = stated(sent)
    if not pairs:
        return False
    rules, counts, denominators, complements = _known(ev)
    if not rules:
        return False
    return all((denom is None or denom in denominators)
               and (count in counts or count in complements)
               for count, denom in pairs)


def check(sent, ev, issues, Issue):
    pairs = stated(sent)
    if not pairs:
        return False
    rules, counts, denominators, complements = _known(ev)
    if not rules and not counts:
        return False

    groups = populations(ev)
    handled = False
    for count, denom in pairs:
        if denom is not None and count > denom:
            handled = True
            issues.append(Issue("error", "impossible count",
                                f"{count} of {denom} counts more than the population "
                                f"it counts within", sent))
            continue
        if denom is not None and denom not in denominators:
            if denom in groups:
                # A figure's own rows. Whatever the sentence says about them is for
                # the value checks to settle; this one has nothing to add.
                continue
            handled = True
            issues.append(Issue(
                "error", "wrong denominator",
                f"{denom} is not a population any figure here holds or counts within; "
                f"the derivation gives "
                f"{', '.join(str(d) for d in sorted(denominators)) or 'none'} and the "
                f"figures hold {', '.join(str(g) for g in sorted(groups))}",
                sent))
            continue
        handled = True
        if count in counts or count in complements:
            match = next((r for r in rules if r["count"] == count), None)
            if match is None and count in complements:
                r = complements[count]
                issues.append(Issue(
                    "info", "verified",
                    f"{count} of {r['denominator']} is the remainder after "
                    f"{r['count']} satisfy {r['predicate']!r}", sent))
                continue
            if match:
                where = ("counted here from " + match["source_file"]
                         if match["computed_here"] else "as published")
                issues.append(Issue(
                    "info", "verified",
                    f"{count} of {match['denominator']} satisfy "
                    f"{match['predicate']!r} ({where})", sent))
            else:
                issues.append(Issue("info", "verified",
                                    f"{count} is a value plotted in the findings", sent))
            continue
        issues.append(Issue(
            "error", "count not in the findings",
            f"{count} is not a count any figure here derives. Derived counts: "
            f"{', '.join(str(c) for c in sorted(counts | set(complements))) or 'none'}",
            sent))
    return handled
