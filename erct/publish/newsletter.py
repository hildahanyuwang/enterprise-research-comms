"""An email issue: a subject line, an HTML body that survives email clients, and the
same issue as plain text.

Email is not the web. Styles have to be inline, layout has to be tables, images have to
carry their own width, and a reader with images blocked has to be left with something
that still reads. So the HTML here is deliberately old-fashioned, and the plain-text
version is written from the same content rather than stripped out of the markup
afterwards.

Nothing is sent. The output is a file to paste into a mailing tool, plus the text
version that tool will ask for.
"""

from __future__ import annotations

import base64
import html
import re
import textwrap
from pathlib import Path

from .. import palette as P

WIDTH = 600


def _img_data(path):
    path = Path(path)
    return ("data:image/png;base64,"
            + base64.b64encode(path.read_bytes()).decode())


def _figure_png(block, out):
    """The image for a figure block.

    Given `findings`, the chart is redrawn without its own title, subtitle and source,
    because the email sets those in the email's type. Given `png`, the file is used as
    it is, which is right when the figure was made elsewhere.
    """
    if not block.get("findings"):
        return block["png"]
    from ..contract import load_findings
    from ..charts import static
    folder = Path(block["findings"])
    path = folder if folder.name == "findings.json" else folder / "findings.json"
    chart = load_findings(path)["charts"][0]
    bare = dict(chart, title="", subtitle="", footer=[])
    png, _svg = static.render(bare, out / f"_bare_{chart['id']}", width=6.4, dpi=200)
    return png


def _p(text, size=15, color=None, space=14):
    color = color or P.INK_BODY
    return (f'<p style="margin:0 0 {space}px;font-size:{size}px;line-height:1.55;'
            f'color:{color};">{text}</p>')


def build(issue: dict, out_dir, inline_images=True):
    """issue: subject, preheader, kicker, headline, standfirst, blocks[], footer.

    A block is {"type": "text"|"figure"|"list"|"cta"|"rule", ...}. Figures carry a png,
    a caption and a source line.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    body_html, body_text = [], []

    body_text.append(issue["headline"].upper())
    if issue.get("standfirst"):
        body_text.append("")
        body_text.extend(textwrap.wrap(issue["standfirst"], 74))

    for block in issue["blocks"]:
        kind = block.get("type", "text")
        if kind == "text":
            body_html.append(_p(html.escape(block["text"])))
            body_text += ["", *textwrap.wrap(block["text"], 74)]
        elif kind == "heading":
            body_html.append(
                f'<p style="margin:22px 0 8px;font-size:16px;font-weight:700;'
                f'color:{P.INK};">{html.escape(block["text"])}</p>')
            body_text += ["", block["text"].upper()]
        elif kind == "list":
            items = "".join(
                f'<li style="margin:0 0 6px;">{html.escape(i)}</li>'
                for i in block["items"])
            body_html.append(
                f'<ul style="margin:0 0 14px;padding-left:20px;font-size:15px;'
                f'line-height:1.55;color:{P.INK_BODY};">{items}</ul>')
            body_text += [""] + [f"  - {i}" for i in block["items"]]
        elif kind == "figure":
            png = _figure_png(block, out)
            src = _img_data(png) if inline_images else Path(png).name
            body_html.append(
                f'<table role="presentation" width="100%" cellpadding="0" '
                f'cellspacing="0" style="margin:6px 0 16px;"><tr><td>'
                f'<p style="margin:0 0 6px;font-size:14px;font-weight:700;'
                f'color:{P.INK};">{html.escape(block["caption"])}</p>'
                f'<img src="{src}" width="{WIDTH - 48}" alt="'
                f'{html.escape(block["caption"])}" '
                f'style="display:block;width:100%;max-width:{WIDTH - 48}px;height:auto;'
                f'border:0;">'
                f'<p style="margin:6px 0 0;font-size:11px;line-height:1.45;'
                f'color:{P.INK_MUTED};">{html.escape(block.get("source", ""))}</p>'
                f'</td></tr></table>')
            body_text += ["", f"[Figure] {block['caption']}",
                          *textwrap.wrap(block.get("source", ""), 74)]
        elif kind == "cta":
            body_html.append(
                f'<table role="presentation" cellpadding="0" cellspacing="0" '
                f'style="margin:4px 0 18px;"><tr><td bgcolor="{P.BRAND_MID}" '
                f'style="border-radius:3px;"><a href="{html.escape(block["url"])}" '
                f'style="display:inline-block;padding:11px 20px;font-size:15px;'
                f'font-weight:600;color:#ffffff;text-decoration:none;">'
                f'{html.escape(block["label"])}</a></td></tr></table>')
            body_text += ["", f"{block['label']}: {block['url']}"]
        elif kind == "rule":
            body_html.append(
                f'<hr style="border:0;border-top:1px solid {P.RULE};margin:20px 0;">')
            body_text.append("")
            body_text.append("-" * 60)

    head = (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        f'<tr><td style="padding:0 0 10px;border-bottom:3px solid {P.BRAND_DEEP};">'
        f'<span style="font-size:14px;font-weight:700;color:{P.INK};">'
        f'{html.escape(issue.get("byline", ""))}</span>'
        f'<span style="font-size:13px;color:{P.INK_MUTED};">&nbsp;&nbsp;'
        f'{html.escape(issue.get("byline_role", ""))}</span>'
        f'<span style="float:right;font-size:11px;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{P.BRAND_MID};">'
        f'{html.escape(issue.get("kicker", ""))}</span></td></tr></table>'
        f'<h1 style="margin:20px 0 10px;font-size:25px;line-height:1.22;'
        f'font-weight:650;color:{P.INK};">{html.escape(issue["headline"])}</h1>'
    )
    if issue.get("standfirst"):
        head += _p(html.escape(issue["standfirst"]), size=17, color=P.INK_2, space=18)

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light only">
<title>{html.escape(issue['subject'])}</title></head>
<body style="margin:0;padding:0;background:{P.PLANE};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">
{html.escape(issue.get('preheader', ''))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
       style="background:{P.PLANE};padding:24px 12px;">
  <tr><td align="center">
    <table role="presentation" width="{WIDTH}" cellpadding="0" cellspacing="0"
           style="width:100%;max-width:{WIDTH}px;background:{P.PAGE};
                  border:1px solid {P.RULE};">
      <tr><td style="padding:26px 24px 10px;
             font-family:'Open Sans',Segoe UI,Helvetica,Arial,sans-serif;">
        {head}
        {''.join(body_html)}
      </td></tr>
      <tr><td style="padding:16px 24px 24px;border-top:1px solid {P.RULE};
             font-family:'Open Sans',Segoe UI,Helvetica,Arial,sans-serif;
             font-size:11.5px;line-height:1.5;color:{P.INK_MUTED};">
        {html.escape(issue.get('footer', ''))}
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>"""

    text = "\n".join([
        f"Subject: {issue['subject']}", "",
        *body_text, "", "-" * 60,
        *textwrap.wrap(issue.get("footer", ""), 74),
    ])

    (out / "newsletter.html").write_text(page, encoding="utf-8")
    (out / "newsletter.txt").write_text(text, encoding="utf-8")
    (out / "subject.txt").write_text(issue["subject"], encoding="utf-8")
    return {"out": out, "html": out / "newsletter.html", "text": out / "newsletter.txt",
            "subject": issue["subject"],
            "words": len(re.findall(r"[A-Za-z0-9'-]+", "\n".join(body_text)))}
