"""A deck, for the meeting the research has to survive.

Deliberately plain: a title slide, one slide per figure with its finding as the
heading, and a method slide. The figures are the same PNGs every other product uses,
so a number on a slide and a number in the article cannot drift.

The point of the file is that it opens in PowerPoint and in Google Slides, where
someone will move things. Anything clever here would be undone there.
"""

from __future__ import annotations

from pathlib import Path

W_IN, H_IN = 13.333, 7.5          # 16:9


def _hex(token):
    from .. import palette as P
    return {"deep": P.BRAND_DEEP, "mid": P.BRAND_MID, "ink": P.INK,
            "ink2": P.INK_2, "muted": P.INK_MUTED, "page": P.PAGE}[token]


def _rgb(value):
    from pptx.dml.color import RGBColor
    return RGBColor.from_string(value.lstrip("#").upper())


def build_pptx(plan, product, out_dir, figures):
    from pptx import Presentation
    from pptx.util import Emu, Inches, Pt

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W_IN), Inches(H_IN)
    blank = prs.slide_layouts[6]

    def textbox(slide, left, top, width, height, text, *, size, bold=False,
                color="ink", align_right=False):
        from pptx.enum.text import PP_ALIGN
        box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width),
                                       Inches(height))
        tf = box.text_frame
        tf.word_wrap = True
        para = tf.paragraphs[0]
        if align_right:
            para.alignment = PP_ALIGN.RIGHT
        run = para.add_run()
        run.text = str(text)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.name = "Open Sans"
        run.font.color.rgb = _rgb(_hex(color))
        return box

    def band(slide, height=H_IN):
        from pptx.enum.shapes import MSO_SHAPE
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                                       prs.slide_width, Inches(height))
        shape.fill.solid()
        shape.fill.fore_color.rgb = _rgb(_hex("deep"))
        shape.line.fill.background()
        shape.shadow.inherit = False
        return shape

    # --- title -------------------------------------------------------------------
    slide = prs.slides.add_slide(blank)
    band(slide)
    if plan.meta.get("kicker"):
        box = textbox(slide, 0.9, 1.9, 11.5, 0.5, str(plan.meta["kicker"]).upper(),
                      size=13, bold=True, color="page")
    textbox(slide, 0.9, 2.4, 11.5, 2.2, plan.title, size=40, bold=True, color="page")
    if plan.meta.get("standfirst"):
        textbox(slide, 0.9, 4.5, 10.5, 1.6, plan.meta["standfirst"], size=16,
                color="page")
    foot = " · ".join(str(x) for x in (plan.meta.get("byline"), plan.meta.get("date"))
                      if x)
    textbox(slide, 0.9, 6.5, 11.5, 0.5, foot, size=11, color="page")

    # --- one slide per figure ------------------------------------------------------
    wanted = product.get("figures") or list(figures)
    for fid in wanted:
        fig = figures.get(fid)
        if not fig:
            continue
        chart = fig["chart"]
        slide = prs.slides.add_slide(blank)
        textbox(slide, 0.65, 0.45, 12, 1.0, chart.get("title") or fid, size=22,
                bold=True)
        if chart.get("subtitle"):
            textbox(slide, 0.65, 1.15, 12, 0.5, chart["subtitle"], size=12,
                    color="ink2")
        png = Path(fig["png"])
        if png.exists():
            from PIL import Image
            with Image.open(png) as im:
                ratio = im.height / im.width
            avail_w, avail_h = 11.6, 4.9
            width = min(avail_w, avail_h / ratio)
            height = width * ratio
            slide.shapes.add_picture(str(png), Inches((W_IN - width) / 2),
                                     Inches(1.75), Inches(width), Inches(height))
        notes = "\n".join(chart.get("footer", []))
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        textbox(slide, 0.65, 6.85, 12, 0.4,
                (chart.get("footer") or [""])[0][:150], size=9, color="muted")

    # --- method ---------------------------------------------------------------------
    slide = prs.slides.add_slide(blank)
    textbox(slide, 0.65, 0.6, 12, 0.8, "Method and limitations", size=22, bold=True)
    lines = []
    for key in ("methodology", "limitations"):
        if plan.meta.get(key):
            lines.append(str(plan.meta[key]))
    if plan.meta.get("source"):
        lines.append(f"Source: {plan.meta['source']}"
                     + (f" Accessed {plan.meta['access_date']}."
                        if plan.meta.get("access_date") else ""))
    body = slide.shapes.add_textbox(Inches(0.65), Inches(1.5), Inches(12), Inches(5))
    tf = body.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = para.add_run()
        run.text = line
        run.font.size = Pt(13)
        run.font.name = "Open Sans"
        run.font.color.rgb = _rgb(_hex("ink2"))
        para.space_after = Pt(10)

    path = out / f"{product.get('name', 'deck')}.pptx"
    prs.save(str(path))
    return path
