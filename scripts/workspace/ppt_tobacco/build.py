from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
import copy

INK = RGBColor(0x1C, 0x2B, 0x33)
GREEN = RGBColor(0x2F, 0x6B, 0x33)
GREY = RGBColor(0x5A, 0x6B, 0x72)
LIGHT = RGBColor(0xEE, 0xF2, 0xEE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

def tx(slide, x, y, w, h, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, spacing=1.15):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ln; p.alignment = align; p.line_spacing = spacing
        for r in p.runs:
            r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = FONT
    return box

def rule(slide, x, y, w, color=GREEN, weight=2.2):
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(weight))
    ln.fill.solid(); ln.fill.fore_color.rgb = color; ln.line.fill.background()
    return ln

def rect(slide, x, y, w, h, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background()
    return s

# ---------- Slide 1: cover ----------
s = prs.slides.add_slide(blank)
rect(s, 0, 0, 13.333, 7.5, WHITE)
rect(s, 0, 0, 0.28, 7.5, GREEN)
tx(s, 0.95, 0.85, 11.5, 0.5, "第十二届国际大学生智能农业装备创新大赛 · 参赛作品申报材料", 15, color=GREY)
tx(s, 0.95, 1.55, 11.8, 2.2, "智能化烟草秧盘育苗\n一体化装置", 44, bold=True, spacing=1.1)
rule(s, 0.98, 3.62, 3.2)
tx(s, 0.95, 3.85, 11.5, 0.6, "分盘 · 装基质 · 精量播种 · 覆土 · 喷水 · 潮汐供水 · 覆膜 —— 全流程自动化", 17, color=GREEN)
s.shapes.add_picture("/home/hatch/workspace/ppt_tobacco/imgs/img-003.png", Inches(0.95), Inches(4.35), width=Inches(6.2))
tx(s, 10.0, 4.75, 2.9, 2.2, "所属领域\nA2 智能种植农业装备发明\n\n申报单位\n北华大学\n\n2026 年 11 月 17 日", 13.5, color=INK, spacing=1.3)
s.notes_slide.notes_text_frame.text = "封面。作品面向烟草穴盘基质育苗，整机由七个单元串成一条线，下面这张就是整机三维图，五个工位标注与流程一一对应。"

# ---------- Slide 2: problem + scheme + targets ----------
s = prs.slides.add_slide(blank)
tx(s, 0.7, 0.45, 12, 0.6, "为什么要做这台机器", 27, bold=True)
rule(s, 0.73, 1.08, 1.6)
tx(s, 0.7, 1.3, 7.3, 2.6,
   "烟草种子直径只有 0.4～1.3 mm，1 克约 240～260 粒。人工点播很难保证一穴一粒，"
   "多播、漏播、播深不一是常态，直接结果是出苗不齐。\n\n"
   "目前产区育苗仍以人工装盘、播种、覆土、浇水为主，劳动强度大；市面上的育苗设备又普遍功能单一、价格偏高。"
   "本作品把育苗的七道工序做进一台机器，让穴盘从进到出一气呵成。", 15, spacing=1.35)
tx(s, 8.35, 1.3, 4.3, 0.5, "设计目标（样机指标）", 16, bold=True, color=GREEN)
targets = [("210 盘/小时", "整机作业效率"), ("96%", "目标出苗率"), ("≤2%", "空穴率"),
           ("≤3%", "多粒率"), ("1～2 粒", "每穴播种量"), ("<0.5 秒", "异常急停响应")]
yy = 1.85
for val, lab in targets:
    tx(s, 8.35, yy, 1.95, 0.45, val, 17, bold=True, color=INK)
    tx(s, 10.35, yy + 0.04, 2.3, 0.45, lab, 12.5, color=GREY)
    yy += 0.52
tx(s, 0.7, 4.35, 12, 0.5, "整机流程 —— 七个单元", 16, bold=True, color=GREEN)
steps = ["螺旋分盘", "基质填充", "精量播种", "覆土盖种", "雾化喷水", "潮汐供水", "整组覆膜"]
xx = 0.7
for i, st in enumerate(steps):
    b = rect(s, xx, 4.95, 1.62, 0.62, LIGHT if i % 2 == 0 else GREEN)
    tf = b.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = st; p.alignment = PP_ALIGN.CENTER
    for r in p.runs:
        r.font.size = Pt(13.5); r.font.bold = True; r.font.name = FONT
        r.font.color.rgb = INK if i % 2 == 0 else WHITE
    if i < 6:
        tx(s, xx + 1.6, 5.05, 0.25, 0.4, "›", 16, bold=True, color=GREY)
    xx += 1.83
tx(s, 0.7, 5.95, 12, 0.9,
   "穴盘在传送带上依次通过各工位：基质定量填充后刮平、轻墩；播种后覆 0.2～0.4 cm 细基质盖种；"
   "最后叠成潮汐盘组定量注水（涨潮淹没约 2～3 cm），整组覆膜保湿出盘。", 13.5, color=GREY, spacing=1.3)
s.notes_slide.notes_text_frame.text = "先讲痛点再讲指标：种子小到人工没法稳定点播，这是整台机器存在的理由。指标全部来自申报书与研发报告的设计目标，答辩时注意说明是目标值。"

# ---------- Slide 3: innovations + FEA ----------
s = prs.slides.add_slide(blank)
tx(s, 0.7, 0.45, 12, 0.6, "创新点与校核结果", 27, bold=True)
rule(s, 0.73, 1.08, 1.6)
innov = [
    ("定制调孔播种轮", "轮孔按包衣丸化种子粒径定制（孔径起点约 1.3～1.5 mm），轮周长与盘孔距成整数比、同步带传动，轮孔与盘穴逐一对齐，每穴稳定落 1～2 粒。"),
    ("潮汐盘供水", "无孔注水盘与穴盘重叠成潮汐盘组，水位均衡升降、从底部吸水，避免表面冲刷；涨潮淹没约 2～3 cm，保持 10～15 分钟后回水。"),
    ("注水后整组覆膜", "覆膜在注水之后整组进行，膜厚 ≥0.010 mm，压边力度可调、出苗后揭膜，解决传统先覆膜后浇水的水分不均。"),
    ("感知—决策—执行闭环", "单片机接收五组红外与限位信号协调七个单元动作，出现异常 0.5 秒内报警急停；整机装机功率预算 270 W，各工位独立驱动。"),
]
yy = 1.35
for title, body in innov:
    tx(s, 0.7, yy, 2.35, 0.5, title, 15.5, bold=True, color=GREEN)
    tx(s, 3.15, yy, 5.6, 1.1, body, 13, spacing=1.3)
    yy += 1.32
rect(s, 9.05, 1.35, 3.6, 5.3, LIGHT)
tx(s, 9.35, 1.6, 3.0, 0.5, "关键零件有限元校核", 15.5, bold=True)
fea = [("机架", "最大应力 6.84 MPa", "最大变形 0.064 mm"),
       ("分离轮（尼龙）", "最大应力 6.62 MPa", "最大变形 0.059 mm"),
       ("叠盘拨杆", "接触处变形", "最大仅 0.0056 mm")]
yy = 2.25
for name, a, b in fea:
    tx(s, 9.35, yy, 3.0, 0.45, name, 14, bold=True)
    tx(s, 9.35, yy + 0.38, 3.0, 0.7, a + "\n" + b, 12.5, color=GREY, spacing=1.25)
    yy += 1.15
tx(s, 9.35, 5.85, 3.05, 0.8, "三处最大应力均远低于材料屈服强度，无严重应力集中。", 12, color=GREEN, spacing=1.3)
s.notes_slide.notes_text_frame.text = "创新点只讲四条，每条都带数字。右侧是 SolidWorks 有限元结果，数据引自研发报告 4.3 节；注意报告中机架与分离轮处标注了仿真结果待补充，答辩被追问时如实说明。"

prs.save("/home/hatch/workspace/ppt_tobacco/烟草育苗装置_样张3页.pptx")
print("saved")
