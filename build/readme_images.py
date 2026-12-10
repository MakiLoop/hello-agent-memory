"""生成 README 用的图：书名头图（浅色 / 深色两版，含立体书）和两栏目录图。

用法：python build/readme_images.py   （先跑过 build/build.py，目录页码取自 build/qa/anchor_pages.json）
输出：docs/images/header-light.png、header-dark.png、toc.png
"""
import sys, json, html
from pathlib import Path
BK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BK / "build")); sys.path.insert(0, str(BK / "build" / "pylib"))
import build                                   # 复用排版脚本里的标题解析
import pymupdf
from playwright.sync_api import sync_playwright

LANG = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "zh"   # --lang en：英文版的图，输出到 docs/images/en/
build.set_lang(LANG)
EN = LANG == "en"
OUT = BK / "docs" / "images" / "en" if EN else BK / "docs" / "images"; OUT.mkdir(parents=True, exist_ok=True)
SUF = ".en" if EN else ""
SS = 4          # 头图文字按 4 倍渲染，再用 Lanczos 缩到 2 倍输出
FONTS = (BK / "build" / "fonts").as_uri()
E = html.escape
FONT_CSS = f"""
@font-face {{ font-family: S; src: url("{FONTS}/NotoSansSC-Regular.ttf"); font-weight: 400; }}
@font-face {{ font-family: S; src: url("{FONTS}/NotoSansSC-Medium.ttf"); font-weight: 500 600; }}
@font-face {{ font-family: S; src: url("{FONTS}/NotoSansSC-Bold.ttf"); font-weight: 700 900; }}
@font-face {{ font-family: R; src: url("{FONTS}/NotoSerifSC-SemiBold.ttf"); font-weight: 500 600; }}
@font-face {{ font-family: R; src: url("{FONTS}/NotoSerifSC-Bold.ttf"); font-weight: 700 800; }}
@font-face {{ font-family: R; src: url("{FONTS}/NotoSerifSC-Black.ttf"); font-weight: 900; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
"""
if EN:   # 英文版：拉丁字母用 Noto Sans / Noto Serif（同名字体里后定义的、按 unicode-range 覆盖拉丁字符的优先）
    _R = "unicode-range: U+0000-024F, U+2000-206F, U+2100-21FF;"
    FONT_CSS += "".join(f'@font-face {{ font-family: {fam}; src: url("{FONTS}/{f}.ttf"); font-weight: {w}; {_R} }}\n' for fam, f, w in [
        ("S", "NotoSans-Regular", "400"), ("S", "NotoSans-Medium", "500 600"), ("S", "NotoSans-Bold", "700 900"),
        ("R", "NotoSerif-SemiBold", "500 600"), ("R", "NotoSerif-Bold", "700 800"), ("R", "NotoSerif-Black", "900")])

def cover_png():
    """PDF 封面渲染成高清贴图"""
    pdf = build.OUT                      # 对应语言的 PDF
    p = BK / "build" / "cache" / f"cover-hi{SUF}.png"
    pymupdf.open(pdf)[0].get_pixmap(dpi=300).save(p)
    return p

def header(theme, cover):
    ink, sub, muted, rule = (("#163f44", "#23707a", "#6b7b7c", "#9cc1c0") if theme == "light"
                             else ("#f0f6f6", "#8fd3d6", "#a9b5b6", "#4f8f95"))
    T = (dict(h1="How Does AI<br>Remember?", sub="Agent Memory: From Cognitive Principles<br>to System Design", by="by Maki", h1px=68, subpx=27)
         if EN else dict(h1="AI 如何拥有记忆？", sub="Agent Memory：从认知原理到系统设计", by="Maki　著", h1px=76, subpx=31))
    return f"""<!doctype html><meta charset="utf-8"><style>{FONT_CSS}
body {{ width: 1280px; height: 520px; background: transparent; }}
.wrap {{ display: flex; align-items: center; height: 520px; padding: 0 40px 0 64px; }}
.txt {{ flex: 1; }}
.rule {{ width: 64px; height: 3px; background: {rule}; margin-bottom: 26px; }}
h1 {{ font: 900 {T["h1px"]}px/1.15 R; color: {ink}; letter-spacing: .01em; }}
.sub {{ font: 600 {T["subpx"]}px/1.5 R; color: {sub}; margin-top: 18px; }}
.by {{ font: 500 18px/1.6 S; color: {muted}; margin-top: 34px; letter-spacing: .06em; }}
.stage {{ width: 430px; height: 510px; position: relative; }}
.stage::before {{ content: ''; position: absolute; inset: -30px -40px -10px -40px; border-radius: 50%; background: radial-gradient(closest-side, {'rgba(127,195,200,.20)' if theme == 'dark' else 'rgba(255,255,255,0)'}, rgba(127,195,200,0)); }}
</style>
<div class="wrap"><div class="txt"><div class="rule"></div><h1>{T["h1"]}</h1>
<div class="sub">{T["sub"]}</div><div class="by">{T["by"]}</div></div>
<div class="stage"></div></div>"""

def toc():
    pages = json.loads((build.QA / "anchor_pages.json").read_text(encoding="utf-8"))
    L = (dict(pre="Preface", sep=": ", refs="References and Further Reading", about="About the Author", cont=" (cont.)",
              head="Full Table of Contents", note="Page numbers refer to the PDF", width=880, extra="li .t { white-space: normal; } .head h2 { letter-spacing: .01em; }")
         if EN else dict(pre="写在前面", sep="　", refs="参考资料与延伸阅读", about="关于作者", cont="（续）", head="完整章节目录", note="页码对应 PDF", width=780, extra=""))
    rows = [("lv0", L["pre"], pages.get("preface"))]
    for part in build.PARTS:
        _, _, heads = build.render_part(part, [0])
        rows.append(("part", f"{part['label']}{L['sep']}{part['title']}", pages.get(part["id"])))
        for h in heads:
            label = (h["num"] + "\u2002" + h["title"]) if h["level"] == 1 and h["num"] and not EN else h["label"]
            rows.append((f"lv{h['level']}", label, pages.get(h["id"])))
    rows += [("lv0", L["refs"], pages.get("references")), ("lv0", L["about"], pages.get("about"))]
    # 手动分成两栏：在一章的开头处切开，两栏高度尽量接近；右栏若接着某一篇，顶上补一条“（续）”
    w = {"part": 1.6, "lv0": 1.1, "lv1": 1.15, "lv2": 1.0, "lv3": .95}
    total = sum(w[c] for c, _, _ in rows); acc, cut = 0, len(rows)
    for i, (c, _, _) in enumerate(rows):
        if c in ("lv1", "lv0") and acc >= total / 2 - 1: cut = i; break
        acc += w[c]
    cur = next(t for c, t, _ in reversed(rows[:cut]) if c == "part")
    right = [("part", cur.split(L["sep"])[0] + L["cont"], None)] + rows[cut:]
    def ul(rs): return "<ul>" + "".join(f'<li class="{c}"><span class="t">{E(t)}</span><span class="p">{p or ""}</span></li>' for c, t, p in rs) + "</ul>"
    li = ul(rows[:cut]) + ul(right)
    return f"""<!doctype html><meta charset="utf-8"><style>{FONT_CSS}
body {{ width: {L["width"]}px; background: transparent; }}
.card {{ background: #fcfaf6; border-radius: 12px; padding: 26px 30px 24px; border: 1px solid #e4e0d6; }}
.head {{ display: flex; align-items: baseline; justify-content: space-between; border-top: 3px solid #23707a; padding-top: 18px; margin-bottom: 18px; }}
.head h2 {{ font: 900 26px/1.2 R; color: #163f44; letter-spacing: .06em; }}
.head span {{ font: 400 14px S; color: #6b7b7c; }}
.cols {{ display: flex; gap: 28px; align-items: flex-start; }}\nul {{ list-style: none; flex: 1; }}
li {{ display: flex; justify-content: space-between; gap: 10px; break-inside: avoid; font: 400 13.4px/1.55 S; color: #2b3132; }}
li .p {{ color: #6b7b7c; font-variant-numeric: tabular-nums; min-width: 22px; text-align: right; }}
li .t {{ white-space: nowrap; }}
li.lv1 .t {{ letter-spacing: -.015em; }}
li.part {{ background: #e8f1ef; border-left: 3px solid #23707a; padding: 4px 10px; margin: 10px 0 6px; font: 700 15.5px/1.5 S; color: #163f44; break-after: avoid; }}
li.part:first-child {{ margin-top: 0; }}
li.lv0 {{ font-weight: 700; color: #163f44; margin: 4px 0; }}
li.lv1 {{ font-weight: 700; color: #163f44; margin-top: 3px; break-after: avoid; }}
li.lv1 .p {{ color: #163f44; }}
li.lv2 {{ padding-left: 1.4em; font-weight: 500; }}
li.lv3 {{ padding-left: 2.6em; color: #34403f; font-size: 12.6px; }}
li.lv3 .p {{ color: #556264; }}
.foot {{ margin-top: 14px; font: 400 12.5px S; color: #8a9697; text-align: right; }}
{L["extra"]}
</style>
<div class="card"><div class="head"><h2>{L["head"]}</h2><span>{L["note"]}</span></div><div class="cols">{li}</div></div>"""

def main():
    cover_file = cover_png(); cover = cover_file.as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 520}, device_scale_factor=SS)
        from PIL import Image
        for theme in ("light", "dark"):
            f = BK / "build" / "cache" / f"readme-header-{theme}{SUF}.html"; f.write_text(header(theme, cover), encoding="utf-8")
            pg.goto(f.as_uri()); pg.wait_for_timeout(1500)
            raw = BK / "build" / "cache" / f"header-{theme}-raw{SUF}.png"
            pg.screenshot(path=str(raw), omit_background=True)
            box = pg.locator(".stage").bounding_box()
            img = Image.open(raw).resize((1280 * 2, 520 * 2), Image.LANCZOS)
            import book3d
            spine = dict(title="How Does AI Remember?", rotate=True) if EN else {}     # 英文版书脊横排旋转
            bk = (book3d.render(cover_file, int(box["width"] * 2), int(box["height"] * 2), **spine) if theme == "light" else
                  book3d.render(cover_file, int(box["width"] * 2), int(box["height"] * 2), rim=.75, spine_base=(36, 96, 103),
                                shadow=.22, ground=(150, 210, 212), **spine))
            img.alpha_composite(bk, (int(box["x"] * 2), int(box["y"] * 2)))
            img.save(OUT / f"header-{theme}.png", optimize=True)
        pg = b.new_page(viewport={"width": 880 if EN else 780, "height": 800}, device_scale_factor=2)
        f = BK / "build" / "cache" / f"readme-toc{SUF}.html"; f.write_text(toc(), encoding="utf-8")
        pg.goto(f.as_uri()); pg.wait_for_timeout(1200)
        pg.locator(".card").screenshot(path=str(OUT / "toc.png"), omit_background=True)
        b.close()
    if EN:   # 英文版封面小图（README 的 PDF 预览入口），与中文版 docs/images/cover.png 同尺寸
        pymupdf.open(build.OUT)[0].get_pixmap(dpi=96).save(OUT / "cover.png")
    print("已生成", [f.name for f in OUT.glob("*.png")])

if __name__ == "__main__":
    main()
