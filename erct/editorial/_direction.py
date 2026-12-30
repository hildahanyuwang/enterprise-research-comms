"""Direction claims: what rose, what fell, and how many of each.

Split out of the main checker because the simple version was wrong in two ways that a
real piece hits immediately.

It assumed a sentence states one direction. "Inflation fell in sixteen and rose in one"
states two, and reading it as "everything rose" because the word `rose` appears turns a
correct sentence into a reported contradiction.

It also looked up a series by name across every chart at once. When two figures plot the
same two periods for different sets of economies, the lookup silently used whichever was
indexed last, so a claim about seventeen economies was tested against a figure holding
two of them.
"""

from __future__ import annotations

import re

RISE = r"(?:rose|increased|grew|climbed|went up|higher|rise[sn]?)"
FALL = r"(?:fell|declined|decreased|dropped|went down|lower|fall[sn]?)"


# "lower in 2024 than in 2022" compares the same two periods as "fell from 2022 to
# 2024" and names them in the opposite order. Read by order of mention alone, the
# sentence says values fell from 2024 to 2022, and the checker reports every correct
# card label as contradicted.
COMPARATIVE = re.compile(
    rf"\b(?:{RISE}|{FALL})\b\s+(?:in|at|for)\b[^.]{{0,40}}?\bthan\b", re.I)


def pairs(ev, hits, find_series, sent=""):
    """Every (chart, first series, second series) the sentence could be about.

    Kept in the order the sentence names them, so `between 2022 and 2024` is read as
    2022 then 2024 whatever order the findings happen to store, and reversed when the
    sentence is a `lower in X than in Y` comparison, where Y comes first in time.
    """
    reversed_order = bool(COMPARATIVE.search(sent))
    out = []
    for cid, chart in ev.charts.items():
        names = [str(s) for s in chart["series"]]
        named = [n for n in hits if n in names]
        if len(named) < 2:
            continue
        s1, s2 = (named[1], named[0]) if reversed_order else (named[0], named[1])
        c1 = {cat: v for (c, s, cat), v in ev.values.items() if c == cid and s == s1}
        c2 = {cat: v for (c, s, cat), v in ev.values.items() if c == cid and s == s2}
        shared = set(c1) & set(c2)
        if shared:
            out.append({"chart": cid, "from": s1, "to": s2,
                        "rising": {k for k in shared if c2[k] > c1[k]},
                        "falling": {k for k in shared if c2[k] < c1[k]},
                        "n": len(shared)})
    return out


def stated_counts(sent, word_number):
    """Integers the sentence states, as digits or as words.

    Single words and hyphenated pairs are read separately. Scanning for two-word spans
    alone swallows `in sixteen` whole, fails to parse it, and moves past the `sixteen`
    that would have parsed.
    """
    out = [int(raw) for raw in re.findall(r"(?<![\w.])(\d+)(?![\d.%])", sent)
           if not 1900 <= int(raw) <= 2100]     # "in 2024 than in 2022" counts nothing
    for raw in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)?", sent):
        n = word_number(raw.lower())
        if n is not None:
            out.append(int(n))
    return out


def check(sent, ev, issues, Issue, find_series, word_number):
    if not re.search(rf"\b{RISE}\b|\b{FALL}\b", sent, re.I):
        return False
    hits = find_series(sent, ev.series)
    if len(hits) < 2:
        return False
    candidates = pairs(ev, hits, find_series, sent)
    if not candidates:
        return False

    says_up = bool(re.search(rf"\b{RISE}\b", sent, re.I))
    says_down = bool(re.search(rf"\b{FALL}\b", sent, re.I))
    counts = set(stated_counts(sent, word_number))

    # "Among its seventeen members ... fell in sixteen" names the size of the group it
    # is about. A two-row figure where one rose and one fell satisfies the sentence's
    # counts by coincidence; naming the group rules it out.
    sized = [c for c in candidates if c["n"] in counts]
    if sized:
        candidates = sized

    if says_up and says_down:
        # A mixed claim. It is verified when some figure splits the way the sentence
        # says it splits, and left to a person when the sentence states no counts.
        for c in candidates:
            if len(c["rising"]) in counts and len(c["falling"]) in counts:
                issues.append(Issue("info", "verified",
                                    f"{len(c['falling'])} fell and {len(c['rising'])} "
                                    f"rose from {c['from']} to {c['to']} in "
                                    f"{c['chart']!r}", sent))
                return True
        if not counts:
            issues.append(Issue("warn", "needs a human",
                                "the sentence states both a rise and a fall without "
                                "saying how many of each", sent))
            return True
        if _about_another_population(candidates, counts):
            if _counted_elsewhere(ev, sent):
                return False
            issues.append(Issue("warn", "needs a human", _other_population_message(
                candidates, counts), sent))
            return True
        best = max(candidates, key=lambda c: c["n"])
        issues.append(Issue(
            "error", "contradicted by the data",
            f"no figure splits the way this says: in {best['chart']!r}, "
            f"{len(best['falling'])} of {best['n']} fell and {len(best['rising'])} "
            f"rose from {best['from']} to {best['to']}", sent))
        return True

    for c in candidates:
        whole = c["rising"] if says_up else c["falling"]
        if len(whole) == c["n"]:
            issues.append(Issue("info", "verified",
                                f"every category {'rises' if says_up else 'falls'} "
                                f"from {c['from']} to {c['to']} in {c['chart']!r}",
                                sent))
            return True
        if counts and len(whole) in counts:
            issues.append(Issue("info", "verified",
                                f"{len(whole)} of {c['n']} "
                                f"{'rose' if says_up else 'fell'} from {c['from']} to "
                                f"{c['to']} in {c['chart']!r}", sent))
            return True
    if counts and _about_another_population(candidates, counts):
        if _counted_elsewhere(ev, sent):
            return False       # a derivation vouches for it; the count check will say so
        issues.append(Issue("warn", "needs a human",
                            _other_population_message(candidates, counts), sent))
        return True
    best = max(candidates, key=lambda c: c["n"])
    issues.append(Issue(
        "error", "contradicted by the data",
        f"the sentence says values {'rose' if says_up else 'fell'} from "
        f"{best['from']} to {best['to']}, but in {best['chart']!r} "
        f"{len(best['rising'])} of {best['n']} rose and {len(best['falling'])} fell",
        sent))
    return True


def _about_another_population(candidates, counts):
    """True when the sentence counts a group none of the figures holds.

    `155 of those 174 economies` is a statement about 174 economies. A figure plotting
    seventeen of them cannot confirm it and cannot refute it either, so calling it a
    contradiction would be the checker overreaching.
    """
    sizes = {c["n"] for c in candidates}
    sizes |= {len(c["rising"]) for c in candidates}
    sizes |= {len(c["falling"]) for c in candidates}
    plausible = {n for n in counts if n > max(sizes)} if sizes else set(counts)
    return bool(plausible) and not (set(counts) & sizes)


def _counted_elsewhere(ev, sent):
    """True when a figure's derivation already accounts for every count stated.

    Before derivations existed, a count no figure plotted could only be sent to a
    person. Now it can be checked, and two verdicts on one sentence read as doubt.
    """
    from ._counts import resolves
    return resolves(sent, ev)


def _other_population_message(candidates, counts):
    sizes = sorted({c["n"] for c in candidates})
    bigger = sorted(n for n in counts if not sizes or n > max(sizes))
    return (f"the sentence counts {', '.join(str(n) for n in bigger[:3])}, which is "
            f"larger than any figure here ({', '.join(str(s) for s in sizes)} rows). "
            f"Check it against the data file by hand.")
