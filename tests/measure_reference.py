"""Measure the typography of a published research page, to calibrate this project's own.

    python tests/measure_reference.py URL [URL ...] --out measurements.json

Reads computed styles from a live page in a local headless browser and writes the
numbers. It records what it measured and leaves everything else absent, so an
unmeasured value never turns into an invented one.

This needs the network, and it is the only part of the project that does. Nothing it
captures is committed: the measurements inform `docs/VISUAL_SPEC.md`, and any
screenshots stay outside the repository.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROBE = """() => {
  const g = (el, p) => el ? getComputedStyle(el)[p] : null;
  let best = null, bestLen = 0;
  document.querySelectorAll('p').forEach(p => {
    const t = (p.innerText || '').trim();
    const r = p.getBoundingClientRect();
    if (t.length < 120 || r.width < 200 || r.width > 1400) return;
    if (t.length > bestLen) { bestLen = t.length; best = p; }
  });
  const h1 = document.querySelector('h1');
  const h2 = document.querySelector('h2');
  const header = document.querySelector('header, [role=banner], .navbar, nav');
  const cap = document.querySelector('figcaption');
  const link = document.querySelector('main a, article a, .content a');
  return {
    url: location.href, title: document.title, viewport: window.innerWidth,
    body: { font: g(document.body,'fontFamily'), color: g(document.body,'color'),
            background: g(document.body,'backgroundColor') },
    paragraph: best ? { width: Math.round(best.getBoundingClientRect().width),
      font: g(best,'fontFamily'), size: g(best,'fontSize'),
      lineHeight: g(best,'lineHeight'), color: g(best,'color'),
      marginBottom: g(best,'marginBottom'), weight: g(best,'fontWeight') } : null,
    h1: h1 ? { size: g(h1,'fontSize'), lineHeight: g(h1,'lineHeight'),
      weight: g(h1,'fontWeight'), font: g(h1,'fontFamily'), color: g(h1,'color'),
      width: Math.round(h1.getBoundingClientRect().width) } : null,
    h2: h2 ? { size: g(h2,'fontSize'), lineHeight: g(h2,'lineHeight'),
      weight: g(h2,'fontWeight') } : null,
    header: header ? { tag: header.tagName,
      height: Math.round(header.getBoundingClientRect().height) } : null,
    figcaption: cap ? { size: g(cap,'fontSize'), color: g(cap,'color') } : null,
    link: link ? { color: g(link,'color'),
                   decoration: g(link,'textDecorationLine') } : null
  };
}"""


def measure(urls, shots_dir=None):
    from playwright.sync_api import sync_playwright
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for url in urls:
            key = url.rstrip("/").split("/")[-1][:48] or "page"
            page = browser.new_context(viewport={"width": 1440, "height": 1000},
                                       color_scheme="light").new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(3500)
                data = page.evaluate(PROBE)
                if shots_dir:
                    Path(shots_dir).mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(Path(shots_dir) / f"{key}_desktop.png"),
                                    full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(800)
                data["mobile_paragraph_width"] = page.evaluate(
                    "()=>{let b=null,s=0;document.querySelectorAll('p').forEach(p=>{"
                    "const t=(p.innerText||'').trim(); if(t.length>s&&t.length>120)"
                    "{s=t.length;b=p;}}); return b?Math.round("
                    "b.getBoundingClientRect().width):null;}") or None
                results[key] = data
            except Exception as e:
                results[key] = {"url": url, "error": str(e)[:300],
                                "note": "not measured; do not fill this in by hand"}
            page.close()
        browser.close()
    return results


def main():
    p = argparse.ArgumentParser()
    p.add_argument("urls", nargs="+")
    p.add_argument("--out", default="measurements.json")
    p.add_argument("--screenshots", help="directory for reference screenshots, "
                                         "kept out of the repository")
    a = p.parse_args()
    results = measure(a.urls, a.screenshots)
    Path(a.out).write_text(json.dumps(results, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0 if all("error" not in r for r in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
