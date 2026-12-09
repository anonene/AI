from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import os

BASE = '/home/hatch/workspace/cover_qianqing'
OUT = os.path.join(BASE, '千顷智割_封面_单页_v2.pptx')
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])

def no_shadow(shape):
    try:
        shape.shadow.inherit = False
    except Exception:
        pass

def set_font(run, name, size, color, bold=False, spacing=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._r.get_or_add_rPr()
    if spacing is not None:
        rPr.set('spc', str(int(spacing * 100)))
    for tag in ('a:latin', 'a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', name)

def textbox(x, y, w, h, text, font, size, color, bold=False, align=PP_ALIGN.CENTER, spacing=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    no_shadow(box)
    tf = box.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_font(run, font, size, color, bold, spacing)
    return box

def pill(x, y, w, h, label, value):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    no_shadow(shape)
    shape.adjustments[0] = 0.5
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string('0B4D2E')
    shape.line.color.rgb = RGBColor.from_string('D9B96A')
    shape.line.width = Pt(1)
    tf = shape.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r1 = p.add_run(); r1.text = label + '  '
    set_font(r1, 'HONOR Sans CN Medium', 13, 'F3DFA7', True)
    r2 = p.add_run(); r2.text = value
    set_font(r2, 'HONOR Sans CN Medium', 15, 'FFFFFF', True)
    return shape

# background, same style as before
bg = slide.shapes.add_picture(os.path.join(BASE, 'cover_bg_consistent.jpg'), 0, 0,
                              width=prs.slide_width, height=prs.slide_height)
no_shadow(bg)
overlay = slide.shapes.add_picture(os.path.join(BASE, 'circuit_overlay.png'), 0, 0,
                                   width=prs.slide_width, height=prs.slide_height)
no_shadow(overlay)
# dark veil for text contrast
veil = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
no_shadow(veil)
veil.fill.solid()
veil.fill.fore_color.rgb = RGBColor.from_string('04240F')
veil.line.fill.background()
# transparency via alpha
solidFill = veil.fill._xPr.find(qn('a:solidFill'))
srgb = solidFill.find(qn('a:srgbClr'))
alpha = srgb.makeelement(qn('a:alpha'), {'val': '42000'})
srgb.append(alpha)

# top bar
textbox(0.55, 0.32, 5.2, 0.45, '北华大学机械工程学院', 'Dream Han Serif CN W27', 20, 'FFFFFF', align=PP_ALIGN.LEFT)
textbox(0.57, 0.78, 5.2, 0.3, 'BEIHUA UNIVERSITY', 'Arial', 10, 'D9C58A', align=PP_ALIGN.LEFT, spacing=2)
textbox(8.2, 0.32, 4.55, 0.45, '千顷智割团队', 'Dream Han Serif CN W27', 20, 'BFE8C8', align=PP_ALIGN.RIGHT)
rice = slide.shapes.add_picture(os.path.join(BASE, 'rice_icon.png'), Inches(7.55), Inches(0.25), height=Inches(0.62))
no_shadow(rice)

# huge title
textbox(1.15, 1.18, 11.0, 1.75, '千顷智割', 'Dream Han Serif CN W27', 118, 'F3DFA7', spacing=10)
# gold rule with rice
rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(4.15), Inches(3.02), Inches(5.03), Pt(2.25))
no_shadow(rule)
rule.fill.solid(); rule.fill.fore_color.rgb = RGBColor.from_string('D9B96A')
rule.line.fill.background()
rice2 = slide.shapes.add_picture(os.path.join(BASE, 'rice_icon.png'), Inches(6.28), Inches(2.78), height=Inches(0.52))
no_shadow(rice2)

textbox(1.65, 3.28, 10.0, 0.62, '再生稻多模态感知智能减损割台总成', 'Dream Han Serif CN W27', 30, 'F7E7B8', spacing=4)
textbox(2.65, 3.98, 8.0, 0.42, '机收减损即增产，精准留茬护高节芽', 'FZQingKeBenYueSongS-R-GB', 17, 'DCEEDD', spacing=3)

# three highlights
cols = [
    ('最低', '籽粒总损失率', '2.12%'),
    ('最准', '休眠芽节位识别准确率', '96.30%'),
    ('最快', '割台高度调节响应', '0.22s'),
]
for i, (head, label, value) in enumerate(cols):
    x = 1.55 + i * 3.55
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.72), Inches(3.15), Inches(1.28))
    no_shadow(card)
    card.adjustments[0] = 0.08
    card.fill.solid(); card.fill.fore_color.rgb = RGBColor.from_string('0A3D22')
    card.line.color.rgb = RGBColor.from_string('C9A85C'); card.line.width = Pt(1)
    sf = card.fill._xPr.find(qn('a:solidFill')); clr = sf.find(qn('a:srgbClr'))
    clr.append(clr.makeelement(qn('a:alpha'), {'val': '68000'}))
    textbox(x, 4.82, 3.15, 0.48, head, 'Dream Han Serif CN W27', 26, 'F3DFA7', spacing=8)
    textbox(x, 5.34, 3.15, 0.34, label, 'HONOR Sans CN Medium', 13.5, 'FFFFFF')
    textbox(x, 5.62, 3.15, 0.34, value, 'HONOR Sans CN Medium', 17, 'FFD970', bold=True)

# bottom pills
pill(1.25, 6.42, 3.35, 0.52, '参赛高校', '北华大学')
pill(4.95, 6.42, 3.65, 0.52, '项目团队', '千顷智割团队')
pill(8.95, 6.42, 3.15, 0.52, '产品型号', '智禾-A1')

prs.save(OUT)
print(OUT)
