from PIL import Image, ImageDraw, ImageFont
import os

BASE = "/home/hatch/workspace/cover_qianqing"
S = 192  # px per inch, 2560x1440
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SANS_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SANS_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
IDX = 2  # SC in TTC

def font(path, pt):
    return ImageFont.truetype(path, int(pt * S / 72), index=IDX)

def xy(x, y):
    return (int(x * S), int(y * S))

GOLD = (239, 200, 110)
GOLD2 = (247, 226, 168)
CREAM = (243, 227, 179)
GREEN = (11, 90, 60)
PANEL = (10, 71, 52)
WHITE = (255, 255, 255)
BODY = (221, 236, 226)

im = Image.open(os.path.join(BASE, "cover_bg_consistent.jpg")).convert("RGBA").resize((2560, 1440))
circuit = Image.open(os.path.join(BASE, "circuit_overlay.png")).convert("RGBA")
circuit = circuit.resize((int(7.4 * S), int(2.75 * S)))
im.alpha_composite(circuit, xy(-0.4, 4.55))
d = ImageDraw.Draw(im, "RGBA")
d.rectangle([xy(0.18, 0.18), xy(13.153, 7.32)], outline=GOLD + (255,), width=3)

# plaque + rice
d.rounded_rectangle([xy(0.62, 0.48), xy(3.97, 1.14)], radius=18, fill=CREAM + (255,), outline=GOLD + (255,), width=3)
rice = Image.open(os.path.join(BASE, "rice_icon.png")).convert("RGBA").resize((int(0.82 * S), int(0.82 * S)))
im.alpha_composite(rice, xy(0.42, 0.34))
d = ImageDraw.Draw(im, "RGBA")

def text(x, y, s, fnt, color, anchor="la", spacing=8, shadow=True):
    if shadow:
        d.multiline_text(xy(x + 0.018, y + 0.018), s, font=fnt, fill=(0, 0, 0, 150), anchor=anchor, spacing=spacing)
    d.multiline_text(xy(x, y), s, font=fnt, fill=color + (255,), anchor=anchor, spacing=spacing)

def center_text(cx, y, s, fnt, color, shadow=True):
    text(cx, y, s, fnt, color, anchor="ma", shadow=shadow)

center_text(2.62, 0.60, "再生稻机收减损", font(SERIF, 20), GREEN, shadow=False)
text(12.77, 0.48, "北华大学", font(SANS_B, 12), GOLD2, anchor="ra")
text(12.77, 0.78, "BEIHUA UNIVERSITY", font(SANS_B, 12), GOLD2, anchor="ra")

text(0.78, 1.42, "千顷智割", font(SERIF, 68), GOLD)
text(0.82, 2.62, "再生稻多模态感知\n智能减损割台总成", font(SERIF, 34), WHITE, spacing=18)
text(0.84, 4.08, "机收减损即增产，精准留茬护高节芽", font(SERIF, 20), GOLD2)

metrics = [("2.12%", "籽粒总损失率"), ("96.30%", "节位识别准确率"),
           ("0.22s", "高度调节响应"), ("24.1%", "田间直行碾压率")]
xx = 0.78
for value, label in metrics:
    d.rounded_rectangle([xy(xx, 5.02), xy(xx + 1.58, 6.00)], radius=20,
                        fill=PANEL + (242,), outline=GOLD + (255,), width=3)
    center_text(xx + 0.79, 5.13, value, font(SANS_B, 19), GOLD2)
    center_text(xx + 0.79, 5.56, label, font(SANS_R, 10.5), BODY, shadow=False)
    xx += 1.70

text(0.82, 6.42, "北华大学机械工程学院 · 千顷智割团队", font(SANS_R, 14), GOLD2)
text(12.55, 6.42, "智禾-A1", font(SANS_B, 16), GOLD2, anchor="ra")

ribbon = Image.open(os.path.join(BASE, "gold_ribbon.png")).convert("RGBA").resize((2560, int(0.42 * S)))
im.alpha_composite(ribbon, xy(0, 6.98))

out = os.path.join(BASE, "千顷智割_封面.png")
im.convert("RGB").save(out)
print(out)
