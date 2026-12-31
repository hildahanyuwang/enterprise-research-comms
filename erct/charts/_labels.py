"""Fitting category labels into the gutter beside a horizontal chart.

Three ways to handle a label that is wider than the space for it, in order of how much
a reader loses: wrap it, shorten it, or cut it off. The last is what a fixed gutter
does, and it does it silently. This module does the first two, and the renderers ask it
how much room to leave rather than guessing.

Measurement is by the figure's own font, not by character count. A count that is ten
per cent low clips the longest label, and the clipping only shows up once the figure is
in a document.
"""

from __future__ import annotations

from functools import lru_cache

NEWLINE = "\n"


@lru_cache(maxsize=20000)
def _measure(text, size, fonts):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    try:
        path = TextPath((0, 0), text, size=size,
                        prop=FontProperties(family=list(fonts), size=size))
        return path.get_extents().width / 72
    except Exception:                                            # noqa: BLE001
        return len(text) * size * 0.55 / 72


def text_inches(text, size, fonts):
    """How wide a string actually is in the figure font, in inches.

    Measured by laying the glyphs out, which is the only way to know, and cached
    because it is not cheap: wrapping one label asks for a measurement per word, and
    an animation draws the same chart thirty times. Without the cache a twenty-frame
    animation spent minutes in bezier arithmetic for answers it already had.
    """
    if isinstance(fonts, str):
        fonts = (fonts,)
    return _measure(str(text), float(size), tuple(fonts))


def wrapped_lines(text, inches, size, fonts):
    """How many lines a string takes at this width."""
    text = (text or "").strip()
    if not text:
        return 0
    lines, current = 1, ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if text_inches(trial, size, fonts) <= inches:
            current = trial
        else:
            lines += 1
            current = word
    return lines


def fit(cats, width, size, fonts, cap=0.42, pad=0.22):
    """Labels that fit: as given, wrapped to two lines, or shortened as a last resort."""
    room = width * cap - pad
    out = []
    for c in cats:
        s = str(c)
        if text_inches(s, size, fonts) <= room:
            out.append(s)
            continue
        lines, current = [], ""
        for word in s.split():
            trial = f"{current} {word}".strip()
            if text_inches(trial, size, fonts) <= room or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
        if len(lines) <= 2:
            out.append(NEWLINE.join(lines))
            continue
        # More than two lines would push the rows apart further than the chart is
        # worth. Keep the first line whole and shorten the second, visibly.
        first, second = lines[0], " ".join(lines[1:])
        while len(second) > 4 and text_inches(second + "...", size, fonts) > room:
            second = second[:-1]
        out.append(first + NEWLINE + second.rstrip() + "...")
    return out


def gutter_inches(cats, width, size, fonts, floor=1.4, cap=0.42, pad=0.22):
    """Room to leave for the labels, once they have been fitted."""
    fitted = fit(cats, width, size, fonts, cap, pad)
    widest = max((text_inches(line, size, fonts)
                  for label in fitted for line in label.split(NEWLINE)), default=0.0)
    return min(max(widest + pad, floor), width * cap)


def row_pitch(cats, width, size, fonts, base, cap=0.42, pad=0.22):
    """Row spacing, widened when any label needs a second line."""
    wrapped = any(NEWLINE in label for label in fit(cats, width, size, fonts, cap, pad))
    return base * (1.45 if wrapped else 1.0)
