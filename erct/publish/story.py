"""A scrolling research story in one file.

One HTML document, opened from a disk with no network: no CDN, no framework, no build
step, no server. The data is the findings file, embedded. The graphic is SVG drawn in
about three hundred lines of plain JavaScript. The animation exists to show a reader
what changed between one step of the argument and the next, which is the only reason a
research graphic should move.

The shape is the one data journalism settled on because it works: a column of text that
scrolls, a graphic that stays, and a graphic that reorganises itself as the reader
arrives at each claim. Marks are keyed by category, so a bar that becomes a dot is the
same bar, and the reader can follow it. What a reader cannot follow, they do not learn
from.

It is not a dashboard. There are no controls the author did not put there on purpose,
and the default view of every scene is the view the author chose.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from jinja2 import Template

from . import _browser
from .. import palette as P

VIEWS = ("bars", "dumbbell", "units", "line", "heatmap")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{{ title }}</title>
<meta name="description" content="{{ standfirst }}">
<style>
:root {
{{ tokens }}
  --measure: 34rem;
  --dur: 620ms;
  --ease: cubic-bezier(.22,.61,.36,1);
}
* { box-sizing: border-box; margin: 0; }
html { scroll-behavior: smooth; }
body { background: var(--page); color: var(--ink-body);
  font: 17px/1.62 "Open Sans","Segoe UI",system-ui,Arial,sans-serif;
  -webkit-font-smoothing: antialiased; }
a { color: var(--link); }
.wrap { max-width: 78rem; margin: 0 auto; padding: 0 1.5rem; }

/* The opener is a band the width of the page, so it is laid out as one. A headline
   capped at 20ch inside a 78rem wrap left two thirds of the band empty and read as a
   column that had lost its neighbour. With an opening number the band is a pair; with
   none, the headline is allowed the width it was already being given. */
header.hero { background: var(--brand-deep); color: #fff; padding: 4.5rem 0 3.4rem; }
header.hero .wrap.paired { display: grid; gap: 3.5rem; align-items: end;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr); }
header.hero .kicker { font-size: .72rem; letter-spacing: .19em; text-transform: uppercase;
  font-weight: 700; color: rgba(255,255,255,.8); }
header.hero h1 { font-size: clamp(2rem, 1.1rem + 3vw, 3.3rem); line-height: 1.08;
  letter-spacing: -.025em; font-weight: 700; margin: .5rem 0 .8rem; max-width: 26ch; }
header.hero .wrap.paired h1 { max-width: 20ch; }
header.hero p { font-size: clamp(1.02rem, .95rem + .3vw, 1.22rem); line-height: 1.45;
  color: rgba(255,255,255,.93); max-width: 52ch; }
header.hero .meta { margin-top: 1.6rem; font-size: .82rem; color: rgba(255,255,255,.75); }
.hero-stat b { display: block; font-size: clamp(3rem, 1.4rem + 5.2vw, 5.6rem);
  line-height: .94; font-weight: 700; letter-spacing: -.035em; color: #fff; }
.hero-stat span { display: block; margin-top: .7rem; font-size: 1rem; line-height: 1.4;
  color: rgba(255,255,255,.88); max-width: 32ch; }

/* The intro keeps a reading measure and gives the width it does not need to a list of
   the questions ahead, so a reader can go straight to the one they came for. */
.intro { padding: 2.6rem 0 .6rem; }
.intro .wrap { display: grid; gap: 3.5rem; align-items: start;
  grid-template-columns: minmax(0, var(--measure)) minmax(0, 1fr); }
.intro .wrap.solo { grid-template-columns: minmax(0, var(--measure)); }
.intro p { font-size: 1.06rem; margin-bottom: 1rem; }
.jump { border-top: 2px solid var(--brand-deep); padding-top: .8rem; }
.jump h2 { font-size: .7rem; letter-spacing: .16em; text-transform: uppercase;
  color: var(--brand-mid); margin-bottom: .6rem; }
.jump ol { list-style: none; counter-reset: j; display: grid; gap: .45rem; }
.jump a { counter-increment: j; display: grid; grid-template-columns: 1.9rem 1fr;
  text-decoration: none; color: var(--ink-2); font-size: .9rem; line-height: 1.35; }
.jump a::before { content: counter(j, decimal-leading-zero); color: var(--ink-muted);
  font-size: .72rem; font-weight: 700; letter-spacing: .08em; padding-top: .18em; }
.jump a:hover, .jump a:focus-visible { color: var(--link); }

.scrolly { display: grid; grid-template-columns: minmax(0, 23rem) minmax(0, 1fr);
  gap: 3.5rem; align-items: start; padding: 1rem 0 2rem;
  transition: grid-template-columns 520ms var(--ease), gap 520ms var(--ease); }
/* Set by a scene that declares `wide`. The text yields a few rem so a figure with
   many units, or a long axis, is read at the size it needs. */
.scrolly.wide { grid-template-columns: minmax(0, 17rem) minmax(0, 1fr); gap: 2.5rem; }
.steps { display: grid; gap: 0; }
.step { min-height: 78vh; display: flex; flex-direction: column; justify-content: center;
  padding: 2.5rem 0; opacity: .34; transition: opacity 420ms var(--ease); }
.step.on { opacity: 1; }
.step h2 { font-size: 1.32rem; line-height: 1.25; font-weight: 700; color: var(--ink);
  letter-spacing: -.012em; margin-bottom: .6rem; }
.step .num { font-size: .68rem; letter-spacing: .16em; text-transform: uppercase;
  font-weight: 700; color: var(--brand-mid); margin-bottom: .5rem; }
.step p { margin-bottom: .8rem; }
.step p strong { color: var(--ink); }
.step .take { border-left: 3px solid var(--editorial); padding: .1rem 0 .1rem .9rem;
  font-size: .95rem; color: var(--ink-2); }

.stage { position: sticky; top: 0; height: 100vh; display: flex; flex-direction: column;
  justify-content: center; padding: 1.5rem 0; }
.stage .fig-head { font-size: .95rem; font-weight: 700; color: var(--ink);
  min-height: 2.6em; transition: opacity 300ms var(--ease); }
.stage .fig-sub { font-size: .78rem; color: var(--ink-muted); margin-top: .2rem; }
/* Clipped to its own box. The gutter is measured from the labels so nothing should
   need to overflow; if the measurement is ever wrong, the figure keeps the mistake
   inside itself rather than painting it over the column of prose beside it. */
.stage svg { width: 100%; height: auto; display: block; overflow: hidden; }
.stage .fig-foot { margin-top: .7rem; font-size: .7rem; line-height: 1.45;
  color: var(--ink-muted); }
.controls { display: flex; flex-wrap: wrap; gap: .4rem; margin: .7rem 0 .2rem; }
.controls button { font: inherit; font-size: .74rem; padding: .3rem .7rem;
  border: 1px solid var(--rule); background: var(--page); color: var(--ink-2);
  cursor: pointer; border-radius: 2px; }
.controls button[aria-pressed="true"] { background: var(--brand-deep); color: #fff;
  border-color: var(--brand-deep); }
.controls button:focus-visible { outline: 2px solid var(--link); outline-offset: 2px; }

.mark { transition: x var(--dur) var(--ease), y var(--dur) var(--ease),
  width var(--dur) var(--ease), height var(--dur) var(--ease),
  cx var(--dur) var(--ease), cy var(--dur) var(--ease), r 300ms var(--ease),
  fill 300ms var(--ease), opacity 300ms var(--ease); }
.lab { transition: y var(--dur) var(--ease), x var(--dur) var(--ease),
  opacity 300ms var(--ease), fill 300ms var(--ease); }
.conn { transition: x1 var(--dur) var(--ease), x2 var(--dur) var(--ease),
  y1 var(--dur) var(--ease), y2 var(--dur) var(--ease), opacity 300ms var(--ease); }
.axis line { stroke: var(--grid); stroke-width: 1; }
.axis text { fill: var(--ink-muted); font-size: 11px; }
.note-line { stroke: var(--editorial); stroke-width: 1.5; stroke-dasharray: 4 3; }
.note-text { fill: var(--editorial); font-size: 11.5px; font-weight: 700; }

.tip { position: fixed; z-index: 20; pointer-events: none; background: var(--brand-deep);
  color: #fff; font-size: .74rem; line-height: 1.35; padding: .35rem .55rem;
  border-radius: 2px; transform: translate(-50%, -115%); white-space: nowrap; }
.tip[hidden] { display: none; }

.outro { padding: 2.4rem 0 1rem; border-top: 2px solid var(--brand-deep);
  margin-top: 2rem; }
.outro h2 { font-size: 1.3rem; margin-bottom: .7rem; color: var(--ink); }
.outro p { max-width: var(--measure); margin-bottom: .9rem; }
.method { background: var(--tint); padding: 1.1rem 1.3rem; font-size: .84rem;
  line-height: 1.55; color: var(--ink-2); margin-top: 1.4rem; }
.method b { color: var(--ink); }
.method p + p { margin-top: .5rem; }
footer { background: var(--brand-deep); color: rgba(255,255,255,.82); font-size: .78rem;
  padding: 1.6rem 0; margin-top: 2.5rem; }

@media (max-width: 900px) {
  header.hero .wrap.paired { grid-template-columns: 1fr; gap: 2rem; }
  header.hero .wrap.paired h1 { max-width: 26ch; }
  .intro .wrap { grid-template-columns: 1fr; gap: 2rem; }
  .scrolly, .scrolly.wide { grid-template-columns: 1fr; gap: 0; }
  .stage { position: sticky; top: 0; height: 58vh; background: var(--page);
    z-index: 5; border-bottom: 1px solid var(--rule); padding-bottom: .6rem; }
  .steps { order: 2; }
  .step { min-height: 62vh; padding: 1.6rem 0; }
}
@media (prefers-reduced-motion: reduce) {
  :root { --dur: 1ms; }
  html { scroll-behavior: auto; }
}
@media print {
  @page { size: A4; margin: 15mm; }
  body { font-size: 10pt; }
  header.hero { background: none; color: var(--ink); padding: 0 0 1rem; }
  header.hero h1 { color: var(--ink); font-size: 20pt; }
  header.hero p, header.hero .meta { color: var(--ink-2); }
  .scrolly, .scrolly.wide { display: block; }
  .stage { position: static; height: auto; break-inside: avoid; margin: 0 0 1rem; }
  .step { min-height: 0; opacity: 1 !important; padding: .4rem 0; break-inside: avoid; }
  .controls, .tip, .jump { display: none !important; }
  header.hero .wrap.paired, .intro .wrap { display: block; }
  .hero-stat { margin-top: .8rem; }
  .hero-stat b { font-size: 24pt; color: var(--ink); }
  .hero-stat span { color: var(--ink-2); }
  footer { background: none; color: var(--ink-muted); }
}
</style></head>
<body>
<header class="hero"><div class="wrap{% if hero_stat %} paired{% endif %}">
  <div>
    {% if kicker %}<div class="kicker">{{ kicker }}</div>{% endif %}
    <h1>{{ title }}</h1>
    <p>{{ standfirst }}</p>
    <div class="meta">{{ meta }}</div>
  </div>
  {% if hero_stat %}<div class="hero-stat">
    <b>{{ hero_stat }}</b>{% if hero_stat_label %}<span>{{ hero_stat_label }}</span>{% endif %}
  </div>{% endif %}
</div></header>

{% if intro %}<section class="intro"><div class="wrap{% if not jump %} solo{% endif %}">
  <div>{% for p in intro %}<p>{{ p }}</p>{% endfor %}</div>
  {% if jump %}<nav class="jump" aria-label="The questions in this story">
    <h2>In this story</h2>
    <ol>{% for j in jump %}<li><a href="#scene-{{ loop.index }}">{{ j }}</a></li>{% endfor %}</ol>
  </nav>{% endif %}
</div></section>{% endif %}

<div class="wrap"><div class="scrolly">
  <div class="steps">
    {% for s in scenes %}
    <section class="step" id="scene-{{ loop.index }}" data-scene="{{ loop.index0 }}">
      <div class="num">{{ "%02d"|format(loop.index) }}</div>
      {% if s.heading %}<h2>{{ s.heading }}</h2>{% endif %}
      {% for p in s.text %}<p>{{ p }}</p>{% endfor %}
      {% if s.take %}<p class="take">{{ s.take }}</p>{% endif %}
    </section>
    {% endfor %}
  </div>
  <div class="stage">
    <div class="fig-head" id="figHead"></div>
    <div class="fig-sub" id="figSub"></div>
    <div id="plot"></div>
    <div class="controls" id="controls"></div>
    <div class="fig-foot" id="figFoot"></div>
  </div>
</div></div>

<section class="outro"><div class="wrap">
  {% if outro_heading %}<h2>{{ outro_heading }}</h2>{% endif %}
  {% for p in outro %}<p>{{ p }}</p>{% endfor %}
  {% if method %}<div class="method">
    {% for m in method %}<p><b>{{ m[0] }}</b> {{ m[1] }}</p>{% endfor %}
  </div>{% endif %}
</div></section>

<footer><div class="wrap">{{ footer }}</div></footer>
<div class="tip" id="tip" hidden></div>

<script>
(function () {
  "use strict";
  var DATA = {{ data }};
  var SCENES = {{ scenes_json }};
  var NS = "http://www.w3.org/2000/svg";
  var plot = document.getElementById("plot");
  var tip = document.getElementById("tip");
  var W = 760, PAD_R = 54, PAD_T = 18, PAD_B = 30;

  function el(tag, attrs, text) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== null) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function tok(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function fmt(v, c) {
    if (v === null || v === undefined) return "no data";
    var s = Number(v).toFixed(c.decimals === undefined ? 1 : c.decimals);
    return (c.unit || "").trim() === "%" ? s + "%" : s;
  }
  function niceMax(v) {
    if (v <= 0) return 1;
    var mag = Math.pow(10, Math.floor(Math.log10(v)));
    return Math.ceil(v / mag * 2) / 2 * mag;
  }
  // --- labels -------------------------------------------------------------------
  // A fixed gutter is fine until a category is called "Consumer prices higher in 2024
  // than in 2021". Right-anchored at a gutter of 170, that label starts outside the
  // viewBox and, because the stage lets its figure overflow, lands on the prose
  // column beside it. The gutter is measured from the labels instead, they wrap to a
  // second line before they are shortened, and the figure is clipped as a backstop.
  var FONT = '13px "Open Sans","Segoe UI",system-ui,Arial,sans-serif';
  var RULER = document.createElement("canvas").getContext("2d");
  var LAB_CAP = 0.42, LAB_PAD = 12, LAB_FLOOR = 110, LINE_H = 15;

  function textWidth(s) {
    RULER.font = FONT;
    return RULER.measureText(String(s)).width;
  }

  function wrapLabel(text, room) {
    var words = String(text).split(/\s+/), lines = [], cur = "";
    for (var i = 0; i < words.length; i++) {
      var trial = cur ? cur + " " + words[i] : words[i];
      if (textWidth(trial) <= room || !cur) { cur = trial; }
      else { lines.push(cur); cur = words[i]; }
    }
    lines.push(cur);
    if (lines.length <= 2) return lines;
    // More than two lines would push the rows further apart than the figure is
    // worth. Keep the first whole and shorten the rest, visibly.
    var rest = lines.slice(1).join(" ");
    while (rest.length > 4 && textWidth(rest + "…") > room) {
      rest = rest.slice(0, -1);
    }
    return [lines[0], rest.replace(/\s+$/, "") + "…"];
  }

  function labelPlan(rows) {
    var room = W * LAB_CAP - LAB_PAD, widest = 0, wrapped = false, map = {};
    rows.forEach(function (r) {
      var lines = wrapLabel(r.category, room);
      map[r.category] = lines;
      if (lines.length > 1) wrapped = true;
      lines.forEach(function (l) { widest = Math.max(widest, textWidth(l)); });
    });
    return { lines: map, wrapped: wrapped,
             gutter: Math.min(Math.max(widest + LAB_PAD, LAB_FLOOR), W * LAB_CAP) };
  }

  function setLines(node, lines, x, yMid) {
    while (node.firstChild) node.removeChild(node.firstChild);
    node.setAttribute("x", x);
    var top = yMid - (lines.length - 1) * LINE_H / 2;
    lines.forEach(function (line, i) {
      node.appendChild(el("tspan", { x: x, y: top + i * LINE_H }, line));
    });
  }

  function hover(node, text) {
    node.addEventListener("mouseenter", function (e) {
      tip.textContent = text; tip.hidden = false;
      tip.style.left = e.clientX + "px"; tip.style.top = e.clientY + "px";
    });
    node.addEventListener("mousemove", function (e) {
      tip.style.left = e.clientX + "px"; tip.style.top = e.clientY + "px";
    });
    node.addEventListener("mouseleave", function () { tip.hidden = true; });
    node.setAttribute("tabindex", "0");
    node.addEventListener("focus", function () {
      var b = node.getBoundingClientRect();
      tip.textContent = text; tip.hidden = false;
      tip.style.left = (b.left + b.width / 2) + "px"; tip.style.top = b.top + "px";
    });
    node.addEventListener("blur", function () { tip.hidden = true; });
  }

  // One live SVG for the whole story. Marks are keyed by category, so a scene change
  // moves the mark a reader is already looking at instead of replacing the picture.
  var svg = el("svg", { viewBox: "0 0 " + W + " 420", role: "img" });
  plot.appendChild(svg);
  var layers = {};
  ["axis", "conn", "mark", "lab", "anno"].forEach(function (name) {
    layers[name] = el("g", { "class": name });
    svg.appendChild(layers[name]);
  });
  var nodes = {};                     // key -> element, kept across scenes

  function keyed(layer, key, tag, attrs, text) {
    var k = layer + ":" + key;
    var n = nodes[k];
    if (!n) {
      n = el(tag, {}, text);
      n.setAttribute("class", layer === "mark" ? "mark" :
                              layer === "lab" ? "lab" :
                              layer === "conn" ? "conn" : "");
      layers[layer].appendChild(n);
      nodes[k] = n;
      for (var a in attrs) if (attrs[a] !== null) n.setAttribute(a, attrs[a]);
      n.setAttribute("opacity", "0");
      requestAnimationFrame(function () { n.setAttribute("opacity", attrs.opacity === undefined ? 1 : attrs.opacity); });
      return n;
    }
    for (var b in attrs) if (attrs[b] !== null) n.setAttribute(b, attrs[b]);
    if (text !== undefined) n.textContent = text;
    n.setAttribute("opacity", attrs.opacity === undefined ? 1 : attrs.opacity);
    return n;
  }

  function sweep(used) {
    Object.keys(nodes).forEach(function (k) {
      if (!used[k]) { nodes[k].setAttribute("opacity", "0"); }
    });
  }

  function rowsFor(scene, c) {
    var rows = c.rows.slice();
    var s0 = scene.series || c.series[0];
    if (scene.only && scene.only.length) {
      rows = rows.filter(function (r) { return scene.only.indexOf(r.category) >= 0; });
    }
    if (scene.sort === "desc" || scene.sort === "asc") {
      rows.sort(function (a, b) {
        var x = a.values[s0], y = b.values[s0];
        if (x === null) return 1;
        if (y === null) return -1;
        return scene.sort === "desc" ? y - x : x - y;
      });
    }
    if (scene.limit) rows = rows.slice(0, scene.limit);
    return rows;
  }

  function isLit(scene, cat) {
    if (!scene.highlight || !scene.highlight.length) return true;
    return scene.highlight.indexOf(cat) >= 0;
  }

  function drawBars(scene, c, rows) {
    var s0 = scene.series || c.series[0];
    var vals = rows.map(function (r) { return r.values[s0]; })
                   .filter(function (v) { return v !== null; });
    var vmax = niceMax(Math.max.apply(null, vals.concat([0])));
    var plan = labelPlan(rows);
    var band = Math.min(46, Math.max(22, 360 / Math.max(1, rows.length)));
    if (plan.wrapped) band = Math.max(band, 2 * LINE_H + 10);
    var H = PAD_T + rows.length * band + PAD_B;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var lab = scene.gutter || plan.gutter, used = {};
    rows.forEach(function (r, i) {
      var y = PAD_T + i * band, v = r.values[s0], lit = isLit(scene, r.category);
      var th = Math.min(26, band - 10);
      var w = v === null ? 0 : Math.max(1, (W - lab - PAD_R) * (v / vmax));
      var bar = keyed("mark", r.category, "rect", {
        x: lab, y: y + (band - th) / 2, width: w, height: th, rx: 2,
        fill: lit ? tok("--brand-mid") : tok("--muted-mark"),
        opacity: v === null ? 0.25 : 1 });
      hover(bar, r.category + ": " + fmt(v, c));
      used["mark:" + r.category] = 1;
      var ln = keyed("lab", r.category, "text", {
        y: null, "font-size": 13, "text-anchor": "end",
        fill: lit ? tok("--ink") : tok("--ink-muted") });
      setLines(ln, plan.lines[r.category], lab - 10, y + band / 2 + 4.5);
      used["lab:" + r.category] = 1;
      keyed("lab", r.category + "|v", "text", {
        x: lab + w + 8, y: y + band / 2 + 4.5, "font-size": 12.5,
        fill: lit ? tok("--ink-2") : tok("--ink-muted") }, fmt(v, c));
      used["lab:" + r.category + "|v"] = 1;
    });
    sweep(used);
  }

  function drawDumbbell(scene, c, rows) {
    var a = c.series[0], b = c.series[1];
    var all = [];
    rows.forEach(function (r) {
      [r.values[a], r.values[b]].forEach(function (v) { if (v !== null) all.push(v); });
    });
    var lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    var sp = (hi - lo) * 0.12 || 1; lo -= sp; hi += sp;
    var plan = labelPlan(rows);
    var band = Math.min(44, Math.max(22, 360 / Math.max(1, rows.length)));
    if (plan.wrapped) band = Math.max(band, 2 * LINE_H + 10);
    var H = PAD_T + 16 + rows.length * band + PAD_B;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var lab = scene.gutter || plan.gutter, used = {};
    var sx = function (v) { return lab + (W - lab - PAD_R - 36) * (v - lo) / (hi - lo); };
    // Two dots on a row mean nothing without saying which is which.
    [[a, 0], [b, 1]].forEach(function (pair, k) {
      var lx = lab + k * 110;
      keyed("axis", "leg" + k, "circle", { cx: lx, cy: 8, r: 5,
        fill: tok("--series-" + (k + 1)) });
      used["axis:leg" + k] = 1;
      keyed("axis", "legt" + k, "text", { x: lx + 10, y: 12, "font-size": 12,
        fill: tok("--ink-2") }, pair[0]);
      used["axis:legt" + k] = 1;
    });
    rows.forEach(function (r, i) {
      var y = PAD_T + 16 + i * band + band / 2, lit = isLit(scene, r.category);
      var va = r.values[a], vb = r.values[b];
      var ln = keyed("lab", r.category, "text", {
        y: null, "font-size": 13, "text-anchor": "end",
        fill: lit ? tok("--ink") : tok("--ink-muted") });
      setLines(ln, plan.lines[r.category], lab - 10, y + 4);
      used["lab:" + r.category] = 1;
      if (va === null || vb === null) return;
      keyed("conn", r.category, "line", {
        x1: sx(va), x2: sx(vb), y1: y, y2: y,
        stroke: lit ? tok("--rule-strong") : tok("--no-data"), "stroke-width": 3,
        "stroke-linecap": "round" });
      used["conn:" + r.category] = 1;
      [[va, "--series-1", "a"], [vb, "--series-2", "b"]].forEach(function (p) {
        var dot = keyed("mark", r.category + "|" + p[2], "circle", {
          cx: sx(p[0]), cy: y, r: 6, fill: lit ? tok(p[1]) : tok("--muted-mark"),
          stroke: tok("--page"), "stroke-width": 2 });
        hover(dot, r.category + ", " + (p[2] === "a" ? a : b) + ": " + fmt(p[0], c));
        used["mark:" + r.category + "|" + p[2]] = 1;
      });
      var gap = vb - va;
      keyed("lab", r.category + "|g", "text", {
        x: Math.max(sx(va), sx(vb)) + 11, y: y + 4, "font-size": 11.5,
        fill: lit ? tok("--ink-2") : tok("--ink-muted") },
        (gap >= 0 ? "+" : "") + gap.toFixed(c.decimals) +
        ((c.unit || "").trim() === "%" ? " pp" : ""));
      used["lab:" + r.category + "|g"] = 1;
    });
    sweep(used);
  }

  function drawUnits(scene, c, rows) {
    // One mark per observation. A reader can count them, and counting is the argument.
    var total = scene.total || rows.length;
    var on = scene.on === undefined ? rows.length : scene.on;
    var cols = scene.columns || Math.ceil(Math.sqrt(total * 1.9));
    var size = Math.max(6, Math.min(18, (W - 40) / cols - 4));
    var step = size + 4;
    var rowsN = Math.ceil(total / cols);
    var H = PAD_T + rowsN * step + PAD_B + 10;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var x0 = (W - (cols * step - 4)) / 2, used = {};
    for (var i = 0; i < total; i++) {
      var cx = x0 + (i % cols) * step, cy = PAD_T + Math.floor(i / cols) * step;
      var m = keyed("mark", "u" + i, "rect", {
        x: cx, y: cy, width: size, height: size, rx: size / 2,
        fill: i < on ? tok("--editorial") : tok("--no-data") });
      used["mark:u" + i] = 1;
    }
    sweep(used);
  }

  function drawLine(scene, c, rows) {
    var H = 360;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var all = [], used = {};
    rows.forEach(function (r) {
      c.series.forEach(function (s) { if (r.values[s] !== null) all.push(r.values[s]); });
    });
    var lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    var sp = (hi - lo) * 0.15 || 1; lo = Math.min(0, lo - sp); hi += sp;
    var px = function (i) { return 60 + i * ((W - PAD_R - 60) / Math.max(1, rows.length - 1)); };
    var py = function (v) { return PAD_T + (H - PAD_T - PAD_B) * (1 - (v - lo) / (hi - lo)); };
    for (var t = 0; t <= 4; t++) {
      var v = lo + (hi - lo) * t / 4, y = py(v);
      keyed("axis", "g" + t, "line", { x1: 60, x2: W - PAD_R, y1: y, y2: y,
                                       stroke: tok("--grid") });
      used["axis:g" + t] = 1;
      keyed("axis", "t" + t, "text", { x: 52, y: y + 4, "font-size": 11,
                                       "text-anchor": "end", fill: tok("--ink-muted") },
            fmt(v, c));
      used["axis:t" + t] = 1;
    }
    c.series.forEach(function (s, si) {
      var pts = [];
      rows.forEach(function (r, i) {
        if (r.values[s] !== null) pts.push([px(i), py(r.values[s])]);
      });
      if (!pts.length) return;
      var lit = isLit(scene, s);
      keyed("conn", "line" + s, "polyline", {
        points: pts.map(function (p) { return p.join(","); }).join(" "),
        fill: "none", stroke: lit ? tok("--series-" + ((si % 8) + 1)) : tok("--muted-mark"),
        "stroke-width": lit ? 2.6 : 1.6 });
      used["conn:line" + s] = 1;
      keyed("lab", "end" + s, "text", {
        x: pts[pts.length - 1][0] + 8, y: pts[pts.length - 1][1] + 4, "font-size": 12,
        fill: lit ? tok("--ink-2") : tok("--ink-muted") }, s);
      used["lab:end" + s] = 1;
    });
    rows.forEach(function (r, i) {
      keyed("axis", "x" + i, "text", { x: px(i), y: H - 8, "font-size": 11.5,
                                       "text-anchor": "middle", fill: tok("--ink-muted") },
            r.category);
      used["axis:x" + i] = 1;
    });
    sweep(used);
  }

  var DRAW = { bars: drawBars, dumbbell: drawDumbbell, units: drawUnits, line: drawLine };

  var state = { scene: -1, extra: {} };

  function render(idx) {
    var scene = SCENES[idx];
    if (!scene) return;
    var merged = {};
    for (var k in scene) merged[k] = scene[k];
    for (var k2 in state.extra) merged[k2] = state.extra[k2];
    var c = DATA[merged.figure];
    if (!c) return;
    document.getElementById("figHead").textContent = merged.fig_head || c.title || "";
    document.getElementById("figSub").textContent = merged.fig_sub || c.subtitle || "";
    document.getElementById("figFoot").innerHTML =
      (c.footer || []).map(function (f) { return "<div>" + f + "</div>"; }).join("");
    (DRAW[merged.view] || drawBars)(merged, c, rowsFor(merged, c));
    buildControls(merged, c);
  }

  function buildControls(scene, c) {
    var host = document.getElementById("controls");
    host.innerHTML = "";
    (scene.controls || []).forEach(function (ctl) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = ctl.label;
      var active = JSON.stringify(state.extra[ctl.set]) === JSON.stringify(ctl.value);
      btn.setAttribute("aria-pressed", String(active));
      btn.addEventListener("click", function () {
        if (active) { delete state.extra[ctl.set]; }
        else { state.extra[ctl.set] = ctl.value; }
        render(state.scene);
      });
      host.appendChild(btn);
    });
  }

  var steps = Array.prototype.slice.call(document.querySelectorAll(".step"));
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      var i = Number(e.target.dataset.scene);
      steps.forEach(function (s) { s.classList.toggle("on", s === e.target); });
      // A scene that needs the room takes it. The column widths are part of the
      // argument: a count of 174 units and a ranking of 17 are not the same picture
      // and should not be given the same frame.
      var deck = document.querySelector(".scrolly");
      if (deck) { deck.classList.toggle("wide", !!SCENES[i].wide); }
      if (i !== state.scene) { state.scene = i; state.extra = {}; render(i); }
    });
  }, { rootMargin: "-45% 0px -45% 0px", threshold: 0 });
  steps.forEach(function (s) { io.observe(s); });

  state.scene = 0;
  steps[0] && steps[0].classList.add("on");
  render(0);
  window.addEventListener("beforeprint", function () {
    steps.forEach(function (s) { s.classList.add("on"); });
  });
})();
</script>
</body></html>"""


def _scene(raw, figures, index):
    if "figure" not in raw:
        raise ValueError(f"scene {index + 1} needs `figure:` naming one of "
                         f"{', '.join(figures) or 'none'}")
    if raw["figure"] not in figures:
        raise ValueError(f"scene {index + 1} names figure {raw['figure']!r}, which is "
                         f"not one of {', '.join(figures) or 'none'}")
    view = raw.get("view", "bars")
    if view not in VIEWS:
        raise ValueError(f"scene {index + 1}: unknown view {view!r}; "
                         f"have {', '.join(VIEWS)}")
    out = {k: v for k, v in raw.items() if k not in {"heading", "text", "take"}}
    out["view"] = view
    return out


def build(spec, out_dir, figures) -> dict:
    """Write one self-contained HTML file. No network, no build step, no server."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # `load_findings` hangs the findings folder off each chart so other steps can find
    # the PNG beside it. That is a Path, and nothing about it belongs in the page.
    data = {fid: {k: v for k, v in f["chart"].items() if not k.startswith("_")}
            for fid, f in figures.items()}
    scenes = spec.get("scenes") or []
    if not scenes:
        raise ValueError("a story needs at least one scene")
    prepared = [_scene(s, data, i) for i, s in enumerate(scenes)]
    text = [{"heading": s.get("heading", ""),
             "text": [s["text"]] if isinstance(s.get("text"), str) else s.get("text", []),
             "take": s.get("take", "")} for s in scenes]
    markup = Template(TEMPLATE).render(
        lang=spec.get("lang", "en"),
        tokens=P.css_variables("light"),
        kicker=spec.get("kicker", ""),
        title=spec.get("title", "Research story"),
        standfirst=spec.get("standfirst", ""),
        meta=spec.get("meta", ""),
        hero_stat=spec.get("hero_stat", ""),
        hero_stat_label=spec.get("hero_stat_label", ""),
        intro=[spec["intro"]] if isinstance(spec.get("intro"), str) else spec.get("intro", []),
        # Only worth offering when there is more than one question to choose between,
        # and only when the scenes are actually named.
        jump=([t["heading"] for t in text] if spec.get("jump", True)
              and len(text) > 2 and all(t["heading"] for t in text) else []),
        scenes=text,
        scenes_json=json.dumps(prepared, ensure_ascii=False),
        data=json.dumps(data, ensure_ascii=False),
        outro_heading=spec.get("outro_heading", ""),
        outro=[spec["outro"]] if isinstance(spec.get("outro"), str) else spec.get("outro", []),
        method=[(m[0], m[1]) for m in spec.get("method", [])],
        footer=spec.get("footer", ""))
    path = out / f"{spec.get('id', 'story')}.html"
    path.write_text(markup, encoding="utf-8")
    return {"html": path, "scenes": len(scenes), "bytes": path.stat().st_size}


def shoot(path, out_dir, *, widths=(1280, 420), print_pdf=True):
    """Still frames, so the story has a form that can be pasted into a deck.

    Not one tall capture of the whole page: a seven-scene story runs to several
    thousand pixels and the browser either refuses it or dies trying. Instead the
    opening screen, then the graphic as it stands at each scene, which is what someone
    actually wants to show.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ImportError("Playwright is needed to photograph the story") from e
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(path).stem
    url = Path(path).resolve().as_uri()
    written = []
    with sync_playwright() as pw:
        browser = _browser.launch(pw)
        for w in widths:
            ctx = browser.new_context(viewport={"width": w, "height": 900},
                                      device_scale_factor=2, color_scheme="light")
            page = ctx.new_page()
            page.goto(url, wait_until="load")
            page.wait_for_timeout(700)
            hero = out / f"{stem}_{w}_open.png"
            page.screenshot(path=str(hero))
            written.append(hero)
            steps = page.locator(".step")
            for i in range(steps.count()):
                steps.nth(i).scroll_into_view_if_needed()
                page.wait_for_timeout(950)
                shot = out / f"{stem}_{w}_scene{i + 1:02d}.png"
                try:
                    page.locator(".stage").screenshot(path=str(shot))
                except Exception:                                # noqa: BLE001
                    page.screenshot(path=str(shot))
                written.append(shot)
            ctx.close()
        if print_pdf:
            ctx = browser.new_context(viewport={"width": 1100, "height": 900},
                                      color_scheme="light")
            page = ctx.new_page()
            page.goto(url, wait_until="load")
            page.wait_for_timeout(700)
            page.emulate_media(media="print")
            pdf = out / f"{stem}_print.pdf"
            page.pdf(path=str(pdf), format="A4", print_background=True,
                     margin={"top": "15mm", "bottom": "15mm",
                             "left": "15mm", "right": "15mm"})
            written.append(pdf)
            ctx.close()
        browser.close()
    return written
