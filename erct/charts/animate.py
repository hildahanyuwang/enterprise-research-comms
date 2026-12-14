"""Animated figures, built from observed values only.

Two motions, and a rule that rules out a third.

    reveal   bars grow from zero to their value. The growth is a wipe, not a claim
             about time, and the survey year stays fixed on screen throughout.
    rounds   a hard cut between observed survey rounds, each round held for a beat
             with its own year label.

Nothing tweens between two survey rounds. A bar sliding from the 2019 value to the
2025 value draws every intermediate position as though it had been measured, and it
was not. Where a round is missing for one category, that frame says so.

MP4 and GIF are written with a locally installed FFmpeg. If FFmpeg is absent the
frames and the animated GIF are still produced and the missing dependency is reported,
rather than a silent half-success.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import palette as P
from . import static


def ffmpeg_path():
    return shutil.which("ffmpeg")


def _frame_figure(chart, width, fraction=1.0, only_series=None, note=""):
    """One frame: the chart drawn with bars scaled by `fraction`, or one series only."""
    c = dict(chart)
    if only_series:
        c["series"] = [only_series]
        c["rows"] = [{"category": r["category"],
                      "values": {only_series: r["values"].get(only_series)}}
                     for r in chart["rows"]]
    if fraction < 1.0:
        # A half-grown bar carries no value label. A viewer reads "19%" as a measured
        # number, and during a wipe it is not one.
        c["labels"] = "none"
        c["rows"] = [{**r, "values": {k: (None if v is None else v * fraction)
                                      for k, v in r["values"].items()}}
                     for r in c["rows"]]
    if note:
        c["subtitle"] = note
    static.apply_style()
    fig = static.RENDERERS[c.get("type", "barh")](c, width)
    return fig


def _axis_max(chart):
    vals = [v for r in chart["rows"] for v in r["values"].values() if v is not None]
    return max(vals) if vals else 1


def render_frames(chart, out_dir, motion="reveal", frames=24, hold=12, width=7.5,
                  dpi=120):
    """Write numbered PNG frames. Returns the list of paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("frame_*.png"):
        old.unlink()
    paths = []
    vmax = _axis_max(chart)

    def save(fig, i):
        # One fixed axis for every frame, so motion never rescales the comparison.
        for ax in fig.axes:
            if chart.get("type", "barh") == "barh":
                ax.set_xlim(0, vmax * 1.18)
        p = out_dir / f"frame_{i:04d}.png"
        fig.savefig(p, dpi=dpi, facecolor=P.PAGE)
        plt.close(fig)
        paths.append(p)
        return p

    if motion == "reveal":
        for i in range(frames):
            t = (i + 1) / frames
            eased = 1 - (1 - t) ** 3
            save(_frame_figure(chart, width, fraction=eased), i)
        for j in range(hold):
            save(_frame_figure(chart, width), frames + j)
    elif motion == "rounds":
        if chart.get("type") in ("dumbbell", "slope"):
            raise ValueError(
                f"a {chart['type']} already shows both rounds at once, so cutting "
                f"between them would draw each round as though the other were not "
                f"measured. Use --motion reveal for this figure, or chart the same "
                f"values as a bar if the cut is the point.")
        if len(chart["series"]) < 2:
            raise ValueError("the 'rounds' motion needs at least two observed series, "
                             f"got {chart['series']}")
        i = 0
        for s in chart["series"]:
            for _ in range(hold):
                label = (f"Survey round {s}" if str(s).strip().isdigit()
                         else str(s))
                save(_frame_figure(chart, width, only_series=s, note=label), i)
                i += 1
    else:
        raise ValueError(f"unknown motion {motion!r}; use 'reveal' or 'rounds'")
    return paths


def encode(frames_dir, out_stem, fps=12, gif=True, mp4=True):
    """MP4 and GIF from the frames. Reports exactly which outputs were produced."""
    frames_dir = Path(frames_dir)
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    produced, skipped = [], []

    if gif:
        from PIL import Image
        files = sorted(frames_dir.glob("frame_*.png"))
        if not files:
            raise FileNotFoundError(f"no frames in {frames_dir}")
        images = [Image.open(f).convert("P", palette=Image.ADAPTIVE) for f in files]
        gif_path = out_stem.with_suffix(".gif")
        images[0].save(gif_path, save_all=True, append_images=images[1:],
                       duration=int(1000 / fps), loop=0, disposal=2)
        produced.append(gif_path)

    if mp4:
        exe = ffmpeg_path()
        if not exe:
            skipped.append("MP4: FFmpeg is not on PATH, so no MP4 was written")
        else:
            mp4_path = out_stem.with_suffix(".mp4")
            cmd = [exe, "-y", "-framerate", str(fps),
                   "-i", str(frames_dir / "frame_%04d.png"),
                   "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2:color=white",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                   str(mp4_path)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0 and mp4_path.exists():
                produced.append(mp4_path)
            else:
                skipped.append(f"MP4: FFmpeg failed: {r.stderr.strip()[-300:]}")
    return produced, skipped


def animate(chart, out_dir, motion="reveal", fps=12, **kw):
    frames_dir = Path(out_dir) / "_frames"
    frames = render_frames(chart, frames_dir, motion=motion, **kw)
    produced, skipped = encode(frames_dir, Path(out_dir) / f"{chart['id']}_{motion}",
                               fps=fps)
    return {"frames": len(frames), "produced": [str(p) for p in produced],
            "skipped": skipped}
