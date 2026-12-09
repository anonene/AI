from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BG   = RGBColor(0x05, 0x33, 0x26)
PANEL= RGBColor(0x0A, 0x47, 0x34)
PANEL2 = RGBColor(0x0D, 0x54, 0x3D)
GOLD = RGBColor(0xEF, 0xC8, 0x6E)
GOLD2= RGBColor(0xF7, 0xE2, 0xA8)
WHITE= RGBColor(0xFF, 0xFF, 0xFF)
BODY = RGBColor(0xDD, 0xEC, 0xE2)
FONT = "Microsoft YaHei"
IMG = "/home/hatch/workspace/ppt_tobacco/imgs/"
COVER_BG = "/home/hatch/workspace/ppt_tobacco/cover_bg.jpg"

prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

def tx(s, x, y, w, h, text, size=14, bold=False, color=BODY, align=PP_ALIGN.LEFT, spacing=1.2):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ln; p.alignment = align; p.line_spacing = spacing
        for r in p.runs:
            r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = FONT
    return box

def shape(s, kind, x, y, w, h, fill=None, line=None, lw=1.0):
    sp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None: sp.fill.background()
    else: sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None: sp.line.fill.background()
    else: sp.line.color.rgb = line; sp.line.width = Pt(lw)
    sp.shadow.inherit = False
    return sp

def pic(s, path, x, y, w, h=None):
    kw = {"width": Inches(w)} if h is None else {"width": Inches(w), "height": Inches(h)}
    p = s.shapes.add_picture(path, Inches(x), Inches(y), **kw)
    p.line.color.rgb = GOLD; p.line.width = Pt(1.4)
    return p

def titlebar(s, title, sub):
    bar = shape(s, MSO_SHAPE.PARALLELOGRAM, 0.45, 0.32, 6.4, 0.78, fill=PANEL2, line=GOLD, lw=1.0)
    bar.adjustments[0] = 0.18
    tx(s, 0.95, 0.44, 2.6, 0.55, title, 25, bold=True, color=WHITE)
    tx(s, 3.15, 0.55, 3.9, 0.45, sub, 12.5, color=GOLD2)
    tx(s, 10.15, 0.42, 2.75, 0.6, "北华大学\nBEIHUA UNIVERSITY", 11, bold=True, color=GOLD2, align=PP_ALIGN.RIGHT, spacing=1.1)

def banner(s, text):
    b = shape(s, MSO_SHAPE.PARALLELOGRAM, 1.1, 6.78, 11.1, 0.52, fill=PANEL2, line=GOLD, lw=0.75)
    b.adjustments[0] = 0.06
    tx(s, 1.3, 6.88, 10.7, 0.4, text, 14.5, bold=True, color=GOLD2, align=PP_ALIGN.CENTER)

def bgfill(s):
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 13.333, 7.5, fill=BG)

# ---------- S1 cover ----------
s = prs.slides.add_slide(blank)
s.shapes.add_picture(COVER_BG, 0, 0, width=Inches(13.333), height=Inches(7.5))
tx(s, 0.7, 0.5, 12, 0.45, "第十二届国际大学生智能农业装备创新大赛", 15, color=GOLD2, align=PP_ALIGN.CENTER)
tx(s, 0.7, 1.15, 12, 2.0, "智能化烟草秧盘育苗一体化装置", 47, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
tx(s, 0.7, 2.28, 12, 0.6, "开启烟草穴盘育苗全流程自动化新纪元", 21, color=WHITE, align=PP_ALIGN.CENTER)
chips = [("高效", "210 盘/小时作业效率"), ("精准", "每穴 1～2 粒精量播种"), ("首创", "潮汐供水与整组覆膜")]
xx = 2.28
for t, d in chips:
    c = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, xx, 3.15, 2.85, 0.92, fill=PANEL, line=GOLD, lw=1.0)
    tx(s, xx, 3.22, 2.85, 0.4, t, 15, bold=True, color=GOLD2, align=PP_ALIGN.CENTER)
    tx(s, xx, 3.58, 2.85, 0.4, d, 11, color=BODY, align=PP_ALIGN.CENTER)
    xx += 3.02
pic(s, IMG + "img-003.png", 4.12, 4.32, 5.1)
tx(s, 0.7, 6.95, 12, 0.4, "参赛赛道：A2 智能种植农业装备发明        申报单位：北华大学        2026 年 11 月", 13, color=GOLD2, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = "封面按模板的深绿描金风格重做：大标题、三个卖点条、整机图居中。"

# ---------- S2 process ----------
s = prs.slides.add_slide(blank)
bgfill(s)
titlebar(s, "装置流程", "详细解剖装置运行原理与流程")
pic(s, IMG + "img-003.png", 0.55, 1.42, 7.3)
tx(s, 0.55, 5.08, 7.3, 0.4, "整机全貌：五大工位在传送带上依次排布", 12, color=GOLD2)
pic(s, IMG + "s19.png", 8.35, 1.45, 2.05, 2.05)
pic(s, IMG + "s07.png", 10.68, 1.45, 2.05, 2.05)
tx(s, 8.35, 3.58, 2.05, 0.35, "精量播种轮", 12, color=GOLD2, align=PP_ALIGN.CENTER)
tx(s, 10.68, 3.58, 2.05, 0.35, "潮汐叠盘样机", 12, color=GOLD2, align=PP_ALIGN.CENTER)
stats = [("210 盘/h", "作业效率"), ("96%", "目标出苗率"), ("≤2%", "空穴率"), ("<0.5 s", "异常急停")]
xx = 8.35
for v, l in stats[:2]:
    shape(s, MSO_SHAPE.OVAL, xx, 4.15, 1.55, 1.55, fill=PANEL, line=GOLD, lw=1.4)
    tx(s, xx - 0.22, 4.52, 2.0, 0.45, v, 15.5, bold=True, color=GOLD2, align=PP_ALIGN.CENTER)
    tx(s, xx - 0.22, 4.95, 2.0, 0.4, l, 11, color=BODY, align=PP_ALIGN.CENTER)
    xx += 2.35
tx(s, 0.55, 5.52, 12.2, 0.4,
   "烟草种子直径仅 0.4～1.3 mm，人工点播多播、漏播、深浅不一，出苗不齐 —— 七道工序串成一线，穴盘不落地、不搬运，全程受控。", 12.5, color=BODY)
steps = ["螺旋分盘", "基质填充", "精量播种", "覆土盖种", "雾化喷水", "潮汐供水", "整组覆膜"]
xx = 0.55
for i, st in enumerate(steps):
    c = shape(s, MSO_SHAPE.CHEVRON, xx, 6.05, 1.78, 0.5, fill=PANEL2 if i % 2 == 0 else GOLD)
    tf = c.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = st; p.alignment = PP_ALIGN.CENTER
    for r in p.runs:
        r.font.size = Pt(12.5); r.font.bold = True; r.font.name = FONT
        r.font.color.rgb = WHITE if i % 2 == 0 else BG
    xx += 1.76
banner(s, "七道工序一次走完 —— 穴盘从进到出，全程无需人工干预")
s.notes_slide.notes_text_frame.text = "左整机、右特写、下流程条，版式对标模板的装置流程页。指标为申报书设计目标。"

# ---------- S3 core tech ----------
s = prs.slides.add_slide(blank)
bgfill(s)
titlebar(s, "核心技术", "人无我有：精量播种 · 潮汐供水 · 整组覆膜")
cols = [
    ("01", "定制调孔播种轮", IMG + "l19.png",
     "轮孔按包衣种子粒径定制（孔径起点约 1.3～1.5 mm），轮周长与盘孔距成整数比，轮孔与盘穴逐一对齐，每穴稳定落 1～2 粒，多粒率 ≤3%。"),
    ("02", "潮汐盘供水", IMG + "l07.png",
     "无孔注水盘与穴盘重叠成潮汐盘组，水位均衡升降、底部吸水不冲刷；涨潮淹没 2～3 cm，保持 10～15 分钟后回水，供水均匀性远超喷淋。"),
    ("03", "注水后整组覆膜", IMG + "l24.png",
     "先注水、后覆膜，顺序反转解决传统工艺水分不均；膜厚 ≥0.010 mm，热切膜压边、力度可调，保湿防烧苗，出苗后整组揭膜。"),
]
xx = 0.55
for num, name, img, body in cols:
    tx(s, xx, 1.35, 1.1, 0.7, num, 30, bold=True, color=GOLD)
    tx(s, xx + 1.05, 1.52, 2.9, 0.5, name, 16.5, bold=True, color=WHITE)
    pic(s, img, xx, 2.15, 3.95, 2.2)
    tx(s, xx, 4.5, 3.95, 1.5, body, 12.5, spacing=1.35)
    xx += 4.22
fea = [("机架最大应力", "6.84 MPa"), ("分离轮最大应力", "6.62 MPa"), ("拨杆最大变形", "0.0056 mm")]
xx = 1.55
tx(s, 0.55, 5.95, 2.2, 0.4, "有限元校核", 14, bold=True, color=GOLD2)
for lab, v in fea:
    tx(s, xx + 1.6, 5.9, 2.3, 0.4, lab, 12, color=BODY)
    tx(s, xx + 1.6, 6.22, 2.3, 0.45, v, 16, bold=True, color=GOLD2)
    xx += 3.35
s.notes_slide.notes_text_frame.text = "三栏对标模板的核心技术页排版；底部为研发报告 4.3 节有限元结果，应力远低于屈服强度。"

prs.save("/home/hatch/workspace/ppt_tobacco/烟草育苗装置_样张3页_v2.pptx")
print("saved v2")
