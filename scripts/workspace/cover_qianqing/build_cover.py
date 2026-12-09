from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from PIL import Image, ImageEnhance, ImageFilter
import os

BASE = "/home/hatch/workspace/cover_qianqing"
ASSETS = os.path.join(BASE, "assets")
OUT_PPTX = os.path.join(BASE, "千顷智割_封面.pptx")

BG = RGBColor(0x05, 0x33, 0x26)
PANEL = RGBColor(0x0A, 0x47, 0x34)
PANEL2 = RGBColor(0x0D, 0x54, 0x3D)
GOLD = RGBColor(0xEF, 0xC8, 0x6E)
GOLD2 = RGBColor(0xF7, 0xE2, 0xA8)
CREAM = RGBColor(0xF3, 0xE3, 0xB3)
GREEN_TEXT = RGBColor(0x0B, 0x5A, 0x3C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY = RGBColor(0xDD, 0xEC, 0xE2)
TITLE_FONT = "DreamHanSerifCN-W27"
BODY_FONT = "OPPOSans-M"
SANS_FONT = "HONORSansCN-Medium"

# --- asset prep: reuse the deck's own background / rice icon / circuit / gold ribbon ---
def black_to_alpha(src, dst, alpha_scale=1.0):
    im = Image.open(src).convert("RGB")
    # luminance as alpha: black becomes transparent, bright artwork stays
    lum = im.convert("L")
    if alpha_scale != 1.0:
        lum = lum.point(lambda v: int(v * alpha_scale))
    out = im.convert("RGBA")
    out.putalpha(lum)
    out.save(dst)
    return dst

def prep_background():
    src = os.path.join(ASSETS, "p1-000.jpg")
    im = Image.open(src).convert("RGB").resize((2560, 1440))
    # darken left side for title readability, keep the harvester on the right
    overlay = Image.new("L", im.size, 0)
    px = overlay.load()
    w, h = im.size
    for x in range(w):
        # strong at left edge, fading to none by 62% width
        t = max(0.0, 1.0 - x / (w * 0.62))
        v = int(150 * (t ** 1.35))
        for y in range(0, h, 4):
            for yy in range(y, min(y + 4, h)):
                px[x, yy] = v
    black = Image.new("RGB", im.size, (2, 26, 19))
    im = Image.composite(black, im, overlay)
    im = ImageEnhance.Color(im).enhance(1.03)
    im = ImageEnhance.Brightness(im).enhance(0.96)
    dst = os.path.join(BASE, "cover_bg_consistent.jpg")
    im.save(dst, quality=92)
    return dst

COVER_BG = prep_background()
RICE = black_to_alpha(os.path.join(ASSETS, "p1-012.jpg"), os.path.join(BASE, "rice_icon.png"))
CIRCUIT = black_to_alpha(os.path.join(ASSETS, "p1-001.jpg"), os.path.join(BASE, "circuit_overlay.png"), alpha_scale=0.42)
RIBBON = black_to_alpha(os.path.join(ASSETS, "p1-028.jpg"), os.path.join(BASE, "gold_ribbon.png"), alpha_scale=0.9)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]
s = prs.slides.add_slide(blank)

def set_font(run, name):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", name)

def tx(x, y, w, h, text, size=14, bold=False, color=BODY, align=PP_ALIGN.LEFT,
       spacing=1.15, font=BODY_FONT, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = ln
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        set_font(run, font)
    return box

def shape(kind, x, y, w, h, fill=None, line=None, lw=1.0):
    sp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(lw)
    sp.shadow.inherit = False
    return sp

# background + deck motifs
s.shapes.add_picture(COVER_BG, 0, 0, width=Inches(13.333), height=Inches(7.5))
s.shapes.add_picture(CIRCUIT, Inches(-0.4), Inches(4.55), width=Inches(7.4), height=Inches(2.75))
# thin gold frame like inner pages
frame = shape(MSO_SHAPE.RECTANGLE, 0.18, 0.18, 12.973, 7.14, fill=None, line=GOLD, lw=1.1)

# top-left plaque with rice icon, matching inner-page section labels
plaque = shape(MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, 0.48, 3.35, 0.66, fill=CREAM, line=GOLD, lw=1.2)
plaque.adjustments[0] = 0.08
s.shapes.add_picture(RICE, Inches(0.42), Inches(0.34), width=Inches(0.82), height=Inches(0.82))
tx(1.28, 0.60, 2.55, 0.45, "再生稻机收减损", 20, bold=True, color=GREEN_TEXT,
   align=PP_ALIGN.CENTER, font=TITLE_FONT)

tx(10.05, 0.48, 2.72, 0.62, "北华大学\nBEIHUA UNIVERSITY", 12, bold=True,
   color=GOLD2, align=PP_ALIGN.RIGHT, spacing=1.08, font=SANS_FONT)

# title block
tx(0.78, 1.42, 6.9, 1.15, "千顷智割", 68, bold=True, color=GOLD, font=TITLE_FONT, spacing=1.0)
tx(0.82, 2.62, 6.7, 1.25, "再生稻多模态感知\n智能减损割台总成", 34, bold=True,
   color=WHITE, font=TITLE_FONT, spacing=1.18)
tx(0.84, 4.08, 6.5, 0.5, "机收减损即增产，精准留茬护高节芽", 20, bold=True,
   color=GOLD2, font=TITLE_FONT)

# metric chips, same deep-green/gold panel language as previous cover script
metrics = [
    ("2.12%", "籽粒总损失率"),
    ("96.30%", "节位识别准确率"),
    ("0.22s", "高度调节响应"),
    ("24.1%", "田间直行碾压率"),
]
xx = 0.78
for value, label in metrics:
    chip = shape(MSO_SHAPE.ROUNDED_RECTANGLE, xx, 5.02, 1.58, 0.98, fill=PANEL, line=GOLD, lw=1.0)
    chip.adjustments[0] = 0.10
    tx(xx, 5.13, 1.58, 0.42, value, 19, bold=True, color=GOLD2,
       align=PP_ALIGN.CENTER, font=SANS_FONT)
    tx(xx, 5.56, 1.58, 0.34, label, 10.5, color=BODY,
       align=PP_ALIGN.CENTER, font=BODY_FONT)
    xx += 1.70

tx(0.82, 6.42, 6.8, 0.42, "北华大学机械工程学院 · 千顷智割团队", 14, color=GOLD2, font=BODY_FONT)
tx(9.55, 6.42, 3.0, 0.42, "智禾-A1", 16, bold=True, color=GOLD2,
   align=PP_ALIGN.RIGHT, font=SANS_FONT)

# gold ribbon along the bottom, from the deck itself
s.shapes.add_picture(RIBBON, Inches(0), Inches(6.98), width=Inches(13.333), height=Inches(0.42))

s.notes_slide.notes_text_frame.text = "封面：沿用原 deck 深绿底、割台主图、稻穗标识与金色衬线标题；指标取自核心产品与检测报告页。"
prs.save(OUT_PPTX)
print(OUT_PPTX)
