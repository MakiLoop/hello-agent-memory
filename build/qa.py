# 质检：把成品 PDF 逐页渲染成 PNG，并拼成每张 12 页的联系表（build/qa/sheet-N.png）
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "pylib"))
import pymupdf as fitz
from PIL import Image, ImageDraw
BK = pathlib.Path(__file__).resolve().parent.parent
pdf = next((BK / "dist").glob("*.pdf"))
out = BK / "build" / "qa" / "pages"; out.mkdir(parents=True, exist_ok=True)
doc = fitz.open(pdf)
ims = []
for i, pg in enumerate(doc):
    pix = pg.get_pixmap(dpi=110)
    p = out / f"p{i+1:02d}.png"; pix.save(p)
    ims.append(p)
W, H = 420, 594
for s in range(0, len(ims), 12):
    sheet = Image.new("RGB", (W * 4 + 50, (H + 30) * 3 + 20), "#888")
    d = ImageDraw.Draw(sheet)
    for k, p in enumerate(ims[s:s + 12]):
        im = Image.open(p).convert("RGB").resize((W, H))
        x, y = 10 + (k % 4) * (W + 10), 10 + (k // 4) * (H + 30)
        sheet.paste(im, (x, y)); d.text((x + 4, y + H + 4), f"p{s + k + 1}", fill="white")
    sheet.save(BK / "build" / "qa" / f"sheet-{s // 12 + 1}.png")
print(len(ims), "pages")

# 页底留白：正文最后一块内容（文字或图片）到版心底部的距离，超过版心 25% 的页列出来
TOP, BOT = 24 * 72 / 25.4, (297 - 22) * 72 / 25.4      # 版心上下边（pt）
H = BOT - TOP
print("页底留白超过 25% 的页（不含章末）：")
for i, pg in enumerate(doc):
    ys = [b[3] for b in pg.get_text("blocks") if b[1] > TOP + 10 and b[3] < BOT - 4]
    ys += [r.y1 for im in pg.get_images() for r in pg.get_image_rects(im[0])]
    if not ys: continue
    gap = (BOT - max(ys)) / H
    nxt = doc[i + 1].get_text()[:80].replace("\n", " ") if i + 1 < len(doc) else ""
    if gap > .25:
        print(f"  p{i+1}: 留白 {gap:.0%}  下一页开头：{nxt[:40]}")
