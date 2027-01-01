"""The public page's markup and stylesheet.

Separated from the build script because one decides which outputs are allowed out and
the other decides how they look.

The structure follows the reference publication pages the toolkit's visual spec was
measured against: a masthead, a navigation band, a full-bleed title band carrying the
finding, then the work. It does not take the chrome of any institution.

Two rules the layout keeps. A card's image box is derived from the artefact's own
dimensions, so nothing is cropped and nothing is letterboxed. And the page says a thing
once: a card has a title and a line, not a title, a kicker and a paragraph.
"""

from __future__ import annotations

import html


def e(x):
    return html.escape(str(x or ""))


CSS = """
:root{
  --page:#fff; --plane:#f5f7f9; --tint:#e8f2f9; --rule:#dcdfe2;
  --ink:#1a1d21; --body:#333; --ink-2:#4a4f55; --muted:#6b7076;
  --deep:#0c2d4f; --mid:#15609f; --nav:#1769ad; --link:#0b5ea8;
  --tap:44px;
}
*{box-sizing:border-box;margin:0}
html{-webkit-text-size-adjust:100%}
body{background:var(--page);color:var(--body);
  font:17px/1.65 "Open Sans","Segoe UI",system-ui,Arial,sans-serif;
  -webkit-font-smoothing:antialiased}
a{color:var(--link)}
img{max-width:100%}
code,pre{font-family:"Cascadia Mono",Consolas,"SF Mono",Menlo,monospace}
.wrap{max-width:68rem;margin:0 auto;padding:0 1.6rem}
:focus-visible{outline:3px solid var(--nav);outline-offset:2px}
.skip{position:absolute;left:-9999px}
.skip:focus{left:1rem;top:.5rem;z-index:20;background:#fff;color:var(--deep);
  padding:.6rem 1rem;font-weight:700}

.masthead{border-bottom:1px solid var(--rule)}
.masthead .wrap{padding-top:1.1rem;padding-bottom:.95rem}
.masthead b{font-size:1.05rem;color:var(--deep);letter-spacing:-.012em;font-weight:700}
.navband{background:var(--nav);position:relative}
.navband::after{content:"";position:absolute;right:0;top:0;bottom:0;width:2.2rem;
  pointer-events:none;background:linear-gradient(90deg,rgba(23,105,173,0),var(--nav))}
@media (min-width:860px){.navband::after{display:none}}
.navband ul{display:flex;list-style:none;margin:0;padding:0;overflow-x:auto;
  scrollbar-width:none}
.navband ul::-webkit-scrollbar{display:none}
.navband a{display:flex;align-items:center;min-height:var(--tap);padding:0 1.05rem;
  color:#fff;text-decoration:none;font-size:.76rem;font-weight:700;
  letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}
.navband a[aria-current]{background:var(--deep)}
.navband a:hover{background:rgba(0,0,0,.14)}

.band{background:linear-gradient(100deg,var(--mid) 0%,var(--deep) 62%);color:#fff;
  padding:3.4rem 0 3.2rem}
/* The finding and the figure it rests on, in the same view. A reader should not have
   to scroll past a headline to find out whether anything stands behind it. */
.band .inner{display:grid;gap:2.6rem;align-items:center}
@media (min-width:980px){
  .band .inner{grid-template-columns:minmax(0,1.05fr) minmax(0,1fr)}
  .band h1{max-width:none}
}
.band figure{margin:0;background:#fff;padding:1rem 1.1rem;border-radius:2px}
.band figure img{display:block;width:100%;height:auto}
.band .kicker{font-size:.7rem;letter-spacing:.2em;text-transform:uppercase;
  font-weight:700;color:rgba(255,255,255,.76)}
.band h1{font-size:clamp(1.85rem,1.1rem+2.6vw,3rem);line-height:1.08;
  letter-spacing:-.026em;font-weight:700;margin:.7rem 0 1rem;max-width:19ch}
.band .stand{font-size:clamp(1rem,.95rem+.3vw,1.1rem);line-height:1.52;
  color:rgba(255,255,255,.94);max-width:52ch}
.band .meta{margin-top:1.9rem;font-size:.79rem;color:rgba(255,255,255,.72)}
.cta{margin-top:1.1rem;display:flex;flex-wrap:wrap;gap:.6rem}
.cta a{display:inline-flex;align-items:center;justify-content:center;
  min-height:var(--tap);padding:0 1.2rem;border-radius:2px;font-size:.87rem;
  font-weight:700;text-decoration:none}
.cta a.go{background:#fff;color:var(--deep)}
.cta a.ghost{border:1px solid rgba(255,255,255,.5);color:#fff}

.hero{background:var(--plane);padding:3rem 0 2.4rem;border-bottom:1px solid var(--rule)}
.hero img{display:block;width:100%;height:auto;background:#fff;border:1px solid var(--rule)}
.hero p{margin-top:.9rem;font-size:.78rem;line-height:1.5;color:var(--muted);max-width:76ch}

main{padding:4rem 0 3.5rem}
section{margin-bottom:4.5rem;scroll-margin-top:1rem}
section:last-child{margin-bottom:1rem}
h2{font-size:clamp(1.15rem,1.02rem+.4vw,1.28rem);font-weight:700;color:var(--ink);
  letter-spacing:-.012em;border-bottom:2px solid var(--deep);padding-bottom:.5rem;
  margin-bottom:1.8rem}
p{max-width:66ch;margin-bottom:.9rem}

.work{display:grid;gap:2rem;align-items:start}
.work article{display:flex;flex-direction:column}
.work article.lead{flex-direction:row;gap:2.2rem;align-items:center}
.rest{display:grid;gap:2rem;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));
  grid-template-rows:auto auto 1fr auto;align-items:start}
@supports (grid-template-rows:subgrid){
  .rest article{display:grid;grid-row:span 4;grid-template-rows:subgrid;gap:0}
}
.rest .shot{align-self:start}
.rest .text{display:contents}
@supports not (grid-template-rows:subgrid){
  .rest .text{display:block}
}
.work .shot{display:block;background:var(--plane);border:1px solid var(--rule);
  overflow:hidden}
.work article.lead .shot{flex:0 0 50%}
.work .shot img{display:block;width:100%;height:100%;object-fit:cover;
  object-position:top center}
.work .text{padding:.95rem 0 0}
.work article.lead .text{padding:0;flex:1}
.rest h3{padding-top:.95rem}
.acts{display:flex;flex-wrap:wrap;gap:1.3rem;align-items:center}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);
  white-space:nowrap}
.work h3{font-size:1.02rem;font-weight:700;color:var(--ink);margin:0 0 .35rem;
  line-height:1.3}
.work article.lead h3{font-size:1.4rem;letter-spacing:-.014em;margin-bottom:.6rem}
.work p{font-size:.88rem;line-height:1.55;color:var(--ink-2);margin:0 0 .6rem;
  max-width:46ch}
.work article.lead p{font-size:1rem;max-width:40ch}
.work .open{display:inline-flex;align-items:center;min-height:2rem;font-size:.85rem;
  font-weight:700;text-decoration:none}
.work .open::after{content:" \\2192";padding-left:.35em}

.studio{display:flex;gap:1.8rem;align-items:center;flex-wrap:wrap;background:var(--tint);
  border-left:4px solid var(--deep);padding:1.6rem 1.8rem}
.studio .studio-text{flex:1 1 16rem}
.studio .shot{flex:1 1 min(34rem,100%);display:block;border:1px solid var(--rule);
  background:#fff;overflow:hidden}
.studio .shot img{display:block;width:100%;height:auto}
.studio p{font-size:.97rem;color:var(--ink-2);margin:0 0 1rem;max-width:52ch}
.studio a{display:inline-flex;align-items:center;justify-content:center;
  min-height:var(--tap);padding:0 1.2rem;background:var(--deep);color:#fff;
  font-size:.86rem;font-weight:700;text-decoration:none;border-radius:2px}

pre{background:var(--plane);border-left:3px solid var(--mid);padding:.9rem 1.1rem;
  overflow-x:auto;font-size:.83rem;line-height:1.6;margin:0}
.cols{display:grid;gap:2.4rem;grid-template-columns:repeat(auto-fit,minmax(18rem,1fr));
  align-items:start}
.small{font-size:.85rem;color:var(--muted);margin-top:.8rem}
.more{display:flex;flex-wrap:wrap;gap:.5rem}
.more a{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 1.05rem;
  border:1px solid var(--rule);font-size:.85rem;text-decoration:none;color:var(--link);
  background:#fff}
details{margin-top:1.8rem;font-size:.85rem;color:var(--muted);max-width:70ch}
details summary{cursor:pointer;color:var(--link);font-weight:700;min-height:2rem;
  display:flex;align-items:center}
details p{margin:.7rem 0 0;max-width:none;color:var(--muted)}
details ul{margin:.6rem 0 0 1.1rem}
details li{margin-bottom:.4rem}
details b{color:var(--ink-2)}
.notes{border-top:2px solid var(--deep);padding-top:1.1rem;font-size:.84rem;
  line-height:1.62;color:var(--ink-2);max-width:74ch}
.notes p{margin-bottom:.55rem;max-width:none}
.notes b{color:var(--ink)}
footer{background:var(--deep);color:rgba(255,255,255,.82);padding:2.2rem 0;font-size:.79rem}
footer a{color:#cfe0f2}

@media (max-width:860px){
  .work article.lead{flex-direction:column;gap:1rem;align-items:stretch}
  .work article.lead .shot{flex:none}
  .work article.lead h3{font-size:1.1rem}
  .work article.lead p{font-size:.88rem;max-width:46ch}
  .work article.lead .text{padding:.95rem 0 0}
}
@media (max-width:620px){
  body{font-size:16px}
  .wrap{padding:0 1.15rem}
  .band{padding:2.6rem 0 2.4rem}
  .band h1{max-width:none}
  .band .meta{margin-top:1.4rem}
  .cta{display:grid;grid-template-columns:1fr;gap:.5rem}
  .hero{padding:1.8rem 0 1.5rem}
  main{padding:2.4rem 0 2.4rem}
  section{margin-bottom:3rem}
  h2{margin-bottom:1.3rem}
  .work{gap:1.8rem}
  .studio{padding:1.2rem 1.3rem;gap:1rem}
  .studio a,.more a{width:100%;justify-content:center}
}
@media print{
  .navband,.cta,.more,details{display:none}
  .band{background:none;color:var(--ink)}
  .band .kicker,.band .stand,.band .meta{color:var(--ink-2)}
  footer{background:none;color:var(--muted)}
  .work article{break-inside:avoid}
}
"""


def card(item, dims, lead=False):
    """One piece of work.

    The picture is a link to the thing it shows, so it carries the description of what
    it shows: a screen reader that reaches it hears the artefact, not "link, image".
    The text link beside it says what it opens for the same reason — a page of four
    cards that all say "Open" tells a reader using a link list nothing at all.
    """
    w, h = dims
    size = f' width="{w}" height="{h}"' if w else ""
    cls = ' class="lead"' if lead else ""
    box = f"{w}/{h}" if w and h else "4/3"
    label = e(item["label"])
    alt = e(item.get("alt") or item["label"])
    return (
        f"<article{cls}>"
        f'<a class="shot" style="aspect-ratio:{box}" href="{e(item["href"])}">'
        f'<img src="{e(item["thumb"])}" alt="{alt}"{size} loading="lazy"></a>'
        f'<div class="text"><h3>{label}</h3>'
        f'<p>{e(item["blurb"])}</p>'
        f'<div class="acts">'
        f'<a class="open" href="{e(item["href"])}">Open<span class="vh"> '
        f'the {label.lower()}</span></a>'
        + (f'<a class="open alt" href="{e(item["also"]["href"])}">'
           f'{e(item["also"]["label"])}<span class="vh"> of the {label.lower()}'
           f'</span></a>' if item.get("also") else "")
        + "</div></div></article>")


def nav(items):
    return "".join(
        f'<li><a href="{e(n["href"])}"'
        f'{" aria-current=\"page\"" if n.get("current") else ""}>{e(n["label"])}</a></li>'
        for n in items)


def render(spec, dims, run=None):
    case = spec["case"]
    site = spec["site"]
    run = run or {}
    made = (f"One brief: {run['figures']} figures and {run['products']} products."
            if run else "One brief: every figure and product it names.")
    # Which products are held back, and why, is a production record. It lives in
    # docs/featured.json, where the build still checks that each one was produced;
    # a reader of the portfolio is owed the work and the way to the rest of it, not
    # the notes from the review that chose between them.
    featured = spec["featured"]
    lead = next((f for f in featured if f.get("primary")), featured[0])
    rest = [f for f in featured if f is not lead]
    studio = spec["studio"]
    cat = spec["catalogue"]
    repo = site.get("repo", "")
    hero = case["hero"]
    hw, hh = dims.get(hero["src"], (None, None))
    dim_attr = f' width="{hw}" height="{hh}"' if hw else ""
    img = f'<img src="{e(hero["src"])}" alt="{e(hero["alt"])}"{dim_attr}>'
    sources = ""
    if hero.get("narrow"):
        sources += f'<source media="(max-width: 620px)" srcset="{e(hero["narrow"])}">'
    if hero.get("wide"):
        sources += f'<source media="(min-width: 980px)" srcset="{e(hero["wide"])}">'
    picture = f"<picture>{sources}{img}</picture>" if sources else img

    # A link to a running interface is easier to trust when you can see it first.
    sw, sh = dims.get(studio.get("thumb"), (None, None))
    studio_shot = ""
    if studio.get("thumb"):
        size = f' width="{sw}" height="{sh}"' if sw else ""
        studio_shot = (f'<a class="shot" href="{e(studio["href"])}" tabindex="-1" '
                       f'aria-hidden="true"><img src="{e(studio["thumb"])}" '
                       f'alt="{e(studio.get("alt", ""))}"{size} loading="lazy"></a>')

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{e(case['headline'])} — {e(site['wordmark'])}</title>
<meta name="description" content="{e(case['standfirst'][:180])}">
<style>{CSS}</style></head>
<body>
<a class="skip" href="#work">Skip to the work</a>

<div class="masthead"><div class="wrap"><b>{e(site['wordmark'])}</b></div></div>
<nav class="navband" aria-label="Sections"><div class="wrap" style="padding:0">
  <ul>{nav(site['nav'])}</ul>
</div></nav>

<div class="band"><div class="wrap"><div class="inner">
  <div>
    <p class="kicker">{e(case['kicker'])}</p>
    <h1>{e(case['headline'])}</h1>
    <p class="stand">{e(case['standfirst'])}</p>
    <p class="meta">{e(case['byline'])} · {e(case['date'])}</p>
    <div class="cta">
      <a class="go" href="{e(lead['href'])}">Open the {e(lead['label']).lower()}</a>
      <a class="ghost" href="{e(studio['href'])}">{e(studio['label'])}</a>
    </div>
  </div>
  <figure>
    {picture}
  </figure>
</div></div></div>

<main><div class="wrap">

<section id="work">
  <h2>The work</h2>
  <div class="work">
    {card(lead, dims.get(lead['thumb'], (None, None)), lead=True)}
    <div class="rest">
      {"".join(card(f, dims.get(f['thumb'], (None, None))) for f in rest)}
    </div>
  </div>
</section>

<section id="studio">
  <h2>{e(studio['label'])}</h2>
  <div class="studio">
    {studio_shot}
    <div class="studio-text">
      <p>{e(studio['blurb'])}</p>
      <a href="{e(studio['href'])}">Open the studio</a>
    </div>
  </div>
</section>

<section id="method">
  <h2>How it was made</h2>
  <div class="cols">
    <div>
      <p>One brief names the figures and the products. Each figure is computed once and
         written to a findings file that every product reads, so no number is retyped.</p>
      <p>Before anything is exported, the sentences that state a number are checked
         against that file: values, ranges, directions, counts within a stated
         population, percent against percentage points. A sentence the data
         contradicts stops the build. The argument, the framing and the limitations
         are mine, and no tool checked them.</p>
      <p>The figure above is drawn twice, once for this page and once for a narrow
         column. A chart made wide and then scaled to a phone is not a small chart.</p>
    </div>
    <div>
<pre>cd examples/prices
python -m erct comms run PRODUCTION_BRIEF.md</pre>
      <p class="small">{made} The data is committed, so it runs without a
         network.</p>
    </div>
  </div>
</section>

<section id="all">
  <h2>Technical archive</h2>
  <div class="more">
    <a href="{e(cat['href'])}">{e(cat['label'])}</a>
    <a href="{e(repo)}">Source and tests</a>
    <a href="{e(repo)}/blob/main/docs/THIRD_PARTY.md">Third-party audit</a>
  </div>
  <p class="small">Four pieces are shown here. The run produces more, and the
     catalogue above opens every file it made.</p>
</section>

<section>
  <div class="notes">
    <p><b>Source.</b> {e(case['source'])}</p>
    <p><b>Method.</b> {e(case['method'])}</p>
    <p><b>Limits.</b> {e(case['limits'])}</p>
    <p>Figures were drawn from the published values by the author. No third-party text,
       figure or photograph is reproduced here. Maps use the Natural Earth 1:110m
       basemap, public domain; boundaries and names do not imply any position on legal
       status or territorial claims.</p>
  </div>
</section>

</div></main>

<footer><div class="wrap">
  {e(site['wordmark'])} · {e(case['byline'])} ·
  <a href="{e(repo)}">{e(repo.replace("https://", ""))}</a><br>
  An independent open-source project. Not affiliated with, endorsed by, or a publication
  of the World Bank Group or any other institution named as a data source.
</div></footer>
</body></html>
"""
