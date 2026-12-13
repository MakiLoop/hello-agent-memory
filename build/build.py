"""构建合订本 PDF：src/*.md → book.html（Paged.js 分页，排两遍算目录页码）→ PDF（Playwright Chromium）→ 书签与元数据（pymupdf）→ 自动核对

用法：python build/build.py            输出 dist/ 下的 PDF，以及 build/qa/ 下的核对报告
依赖：build/pylib（markdown-it-py、mdit-py-plugins，pip --target 装的）、build/node_modules/pagedjs、系统 Python 的 playwright / pymupdf / lxml / Pillow
"""
import sys, re, json, html, time, shutil, threading, functools, http.server, socketserver
from pathlib import Path
BK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BK / "build" / "pylib"))
sys.stdout.reconfigure(encoding="utf-8")
from markdown_it import MarkdownIt
from mdit_py_plugins.container import container_plugin
from lxml import html as LH, etree
from PIL import Image
import pymupdf
from playwright.sync_api import sync_playwright

META = dict(title="AI 如何拥有记忆？", subtitle="Agent Memory：从认知原理到系统设计", edition="上下篇合订本", author="Maki", handle="Pinkman1893",
            version="v1.0.1", date="2026 年 12 月", profile="https://linux.do/u/Pinkman1893")
PARTS = [
    dict(id="part-1", key="p1", label="上篇", title="认知科学与理论基础", desc="Agent Memory 的思想起源、四类记忆、记忆与上下文、上下文工程",
         orig="科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（上）", url="https://linux.do/t/topic/3236449", date="2026 年 11 月 24 日", src="part1.md"),
    dict(id="part-2", key="p2", label="下篇", title="工程实践与系统设计", desc="记忆系统的通用架构、三条数据流、记忆与上下文的交接、典型系统拆解与设计原则",
         orig="【完结篇】科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（下）", url="https://linux.do/t/topic/3312539", date="2026 年 12 月 6 日", src="part2.md"),
]
OTHER = dict(title="科普向｜一文了解世界模型（World Model）：通往 AGI 的可行路径？", url="https://linux.do/t/topic/2816225")
PAPER = (252, 250, 246)
# 个别图缩小一点，免得图被挤到下一页、前一页留出大块空白，或章末只剩一两行单独占一页。
# img：图片缩放比例（%，同时作用于最大宽度和最大高度）；tight：段距稍收紧的章。
# 由 `python build/build.py --fit` 自动算出并存进 build/fit.json
TOC_DEPTH = 3          # PDF 目录收到第几级：2 = 章、节；3 = 再加小节（1. 2. 3.）
FITFILE = BK / "build" / "fit.json"
FIT = json.loads(FITFILE.read_text(encoding="utf-8")) if FITFILE.exists() else {}
FIT.setdefault("img", {}); FIT.setdefault("tight", {})
OUT = BK / "dist" / f"AI如何拥有记忆（上下篇合订本）{META['version']}.pdf"
QA = BK / "build" / "qa"; CACHE = BK / "build" / "cache"
E = html.escape

# ---------------- 语言 ----------------
# 默认排中文版，以上设置都是中文版的；`--lang en` 排英文版：源文件在 src/en/，插图在 assets/en/，
# 适配参数、核对报告、输出 PDF 都是英文版自己的一份，中文版的文件一个都不碰。
LANG = "zh"
SRC = BK / "src"
HTMLNAME, RAWNAME = "book.html", "raw.pdf"
def set_lang(lang):
    global LANG, SRC, META, PARTS, OTHER, FITFILE, FIT, OUT, QA, HTMLNAME, RAWNAME
    if lang == "zh": return
    if lang != "en": raise SystemExit(f"不支持的语言：{lang}")
    LANG, SRC = "en", BK / "src" / "en"
    META = dict(title="How Does AI Remember?", subtitle="Agent Memory: From Cognitive Principles to System Design", edition="Collected Edition",
                author="Maki", handle="Pinkman1893", version="v1.0.1", date="December 2026", profile="https://linux.do/u/Pinkman1893")
    PARTS = [
        dict(id="part-1", key="p1", label="Part I", title="Cognitive Science and Theoretical Foundations",
             desc="The origins of agent memory, the four types of memory, memory and context, and context engineering",
             orig="科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（上）", url="https://linux.do/t/topic/3236449", date="November 24, 2026", src="part1.md"),
        dict(id="part-2", key="p2", label="Part II", title="Engineering Practice and System Design",
             desc="The general architecture of memory systems, the three data flows, the memory–context handoff, representative systems, and design principles",
             orig="【完结篇】科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（下）", url="https://linux.do/t/topic/3312539", date="December 6, 2026", src="part2.md"),
    ]
    OTHER = dict(title="Understanding World Models: A Viable Path to AGI?", url="https://linux.do/t/topic/2816225")
    FITFILE = BK / "build" / "fit.en.json"
    FIT = json.loads(FITFILE.read_text(encoding="utf-8")) if FITFILE.exists() else {}
    FIT.setdefault("img", {}); FIT.setdefault("tight", {})
    OUT = BK / "dist" / f"How-Does-AI-Remember-{META['version']}.pdf"
    QA = BK / "build" / "qa" / "en"
    HTMLNAME, RAWNAME = "book.en.html", "raw.en.pdf"

# ---------------- 素材 ----------------
def prepare_assets():
    sys.path.insert(0, str(BK / "build")); import fonts; fonts.ensure(latin=LANG == "en")   # 静态 TTF 字体，见 build/fonts.py
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [(f, CACHE / f.name) for f in sorted((BK / "assets").glob("*.jpg"))]
    if LANG == "en":   # 英文版插图：assets/en/ → build/cache/en/
        (CACHE / "en").mkdir(exist_ok=True)
        jobs += [(f, CACHE / "en" / f.name) for f in sorted((BK / "assets" / "en").glob("*.jpg"))]
    for f, out in jobs:
        if out.exists() and out.stat().st_mtime > f.stat().st_mtime: continue
        im = Image.open(f).convert("RGB"); w, h = im.size
        corners = [im.getpixel(p) for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
        bg = max(set(corners), key=corners.count)
        if min(bg) > 235:   # 浅色底的插图：把接近底色的像素压平成纸色，图和书页融为一体
            px = im.load()
            for y in range(h):
                for x in range(w):
                    r, g, b = px[x, y]
                    if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= 18: px[x, y] = PAPER
        im.save(out, "JPEG", quality=90, subsampling=0, optimize=True)
    # 封面插画（GPT 同事生成，theme/封面生图/封面-候选-2.png）：底色有轻微噪点，压平成纸色
    cov, out = BK / "theme" / "cover-art.png", CACHE / "cover-art.jpg"
    if not out.exists() or out.stat().st_mtime < cov.stat().st_mtime:
        im = Image.open(cov).convert("RGB"); px = im.load(); w, h = im.size
        bg = im.getpixel((4, 4))
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= 24: px[x, y] = PAPER
        im.save(out, "JPEG", quality=92, subsampling=0, optimize=True)
    a = Image.open(BK / "assets" / "author.png").convert("RGB")
    a.crop((6, 17, 96, 107)).resize((270, 270), Image.LANCZOS).save(CACHE / "author.jpg", quality=92)

# ---------------- markdown → 书页 ----------------
def _lab_box(self, tokens, idx, options, env):
    """::: lab 标题 …… ::: → 正文里的“动手实验”彩色框"""
    t = tokens[idx]
    if t.nesting == 1:
        num, _, title = t.info.strip()[3:].strip().partition(" ")
        return (f'<div class="labbox"><div class="labbox-title"><span class="labbox-tag">{"Lab" if LANG == "en" else "动手实验"} {html.escape(num)}</span>'
                f'{html.escape(title)}</div>\n')
    return "</div>\n"
MD = (MarkdownIt("commonmark", {"html": True, "breaks": True}).enable("table")
      .use(container_plugin, "answer").use(container_plugin, "lab", render=_lab_box))
SHOTS = {"p2-04", "p2-05", "p2-06", "p2-07", "p2-26"}
def frag(s): return LH.fragment_fromstring(s, create_parent="div")
def render_part(part, figno):
    key = part["key"]; root = frag(MD.render((SRC / part["src"]).read_text(encoding="utf-8")))
    heads, c, s, tk = [], 0, 0, 0
    # 第一个标题之前的内容（下篇开头的「注」）放到篇章页
    pre = []
    for el in list(root):
        if el.tag in ("h1", "h2", "h3"): break
        pre.append(el); root.remove(el)
    for el in root.xpath("./h1|./h2|./h3"):
        lvl, title = int(el.tag[1]), re.sub(r"\s+", " ", el.text_content()).strip()
        for ch in list(el): el.remove(ch)
        el.text = None
        if lvl == 1:
            short = ""      # 英文版的章号数字（目录里单独一栏）
            if LANG == "en":   # 英文版标题：# 1. Title / # Introduction / # Afterword
                m = re.match(r"^(\d+)\.\s+(.*)$", title)
                if m: c += 1; s = 0; short = m.group(1); hid, num, ttl = f"{key}-c{c}", f"Chapter {short}", m.group(2)
                elif title == "Introduction": hid, num, ttl = f"{key}-preface", "", "Introduction"
                elif title == "Afterword": hid, num, ttl = f"{key}-afterword", "", "Afterword"
                else: raise SystemExit(f"不认识的一级标题：{title}")
            else:
                m = re.match(r"^([一二三四五六七八九十]+)、\s*(.*)$", title)
                if m: c += 1; s = 0; hid, num, ttl = f"{key}-c{c}", f"第{m.group(1)}章", m.group(2)
                elif title.startswith("前言"): hid, num, ttl = f"{key}-preface", "", "前言"
                elif title.startswith("写在最后"): hid, num, ttl = f"{key}-afterword", "", "写在最后"
                else: raise SystemExit(f"不认识的一级标题：{title}")
            el.tag = "h2"; el.set("class", "chapter"); el.set("id", hid)
            if num:
                a = etree.SubElement(el, "span", {"class": "ch-num"}); a.text = num
                b = etree.SubElement(el, "span", {"class": "ch-sep"}); b.text = ": " if LANG == "en" else "　"
            t = etree.SubElement(el, "span", {"class": "ch-title"}); t.text = ttl
            label = ((f"{short}. " if LANG == "en" else num + "　") + ttl) if num else ttl
            heads.append(dict(level=1, id=hid, num=num, short=short, title=ttl, label=label))
        elif lvl == 2:
            m = re.match(r"^(\d+\.\d+)\s+(.*)$" if LANG == "en" else r"^(（[一二三四五六七八九十]+）)\s*(.*)$", title)
            if not m: raise SystemExit(f"不认识的二级标题：{title}")
            s += 1; tk = 0; hid = f"{key}-c{c}-s{s}"
            el.tag = "h3"; el.set("class", "section"); el.set("id", hid)
            sep = " " if LANG == "en" else ""
            a = etree.SubElement(el, "span", {"class": "sec-num"}); a.text = m.group(1); a.tail = sep + m.group(2)
            heads.append(dict(level=2, id=hid, num=m.group(1), title=m.group(2), label=m.group(1) + sep + m.group(2)))
        else:
            tk += 1; hid = f"{key}-c{c}-s{s}-t{tk}"
            el.tag = "h4"; el.set("class", "topic"); el.set("id", hid); el.text = title
            heads.append(dict(level=3, id=hid, num="", title=title, label=title))
    # 图：单独成段的图片 → figure + 图题
    for p in root.xpath(".//p[img and count(*)=1]"):
        img = p.find("img"); alt = img.get("alt", ""); stem = Path(img.get("src")).stem
        figno[0] += 1; n = figno[0]
        if LANG == "en":
            m = re.match(r"^(.*?)\s*\((Source: [^)]+|Screenshot by the author)\)$", alt)
        else:
            m = re.match(r"^(.*?)（(图源：[^）]+|作者截图)）$", alt)
        cap, srcnote = (m.group(1), m.group(2)) if m else (alt, "")
        sub = ""       # 英文版自己的插图在 build/cache/en/；截图与中文版共用
        if "/assets/en/" in img.get("src"):
            sub = "en/"
            if not (CACHE / "en" / f"{stem}.jpg").exists():
                print("警告：缺英文插图，暂用中文图排版：", stem); sub = ""
        w, h = Image.open(CACHE / f"{sub}{stem}.jpg").size
        cls = "fig" + (" shot" if stem in SHOTS else "") + (" portrait" if h > w * 1.4 else "")
        fig = etree.Element("figure", {"class": cls, "id": f"fig-{n}"})
        attrs = {"src": f"/build/cache/{sub}{stem}.jpg", "alt": cap}
        if stem in FIT["img"]:   # 与 book.css 里 figure.fig img 的最大宽高对应
            s = FIT["img"][stem] / 100
            bw, bh = (82, 105) if stem in SHOTS else (100, 118 if h > w * 1.4 else 112)
            attrs["style"] = f"max-width:{bw * s:.0f}%;max-height:{bh * s:.0f}mm"
        etree.SubElement(fig, "img", attrs)
        fc = etree.SubElement(fig, "figcaption")
        no = etree.SubElement(fc, "span", {"class": "fig-no"}); no.text = f"Figure {n}" if LANG == "en" else f"图 {n}"; no.tail = cap
        if srcnote:
            sn = etree.SubElement(fc, "span", {"class": "fig-src"}); sn.text = srcnote
        p.getparent().replace(p, fig)
    # 论坛里章与章之间的分隔线，书里每章本来就另起一页，留着只会在章末单独占一行（甚至一页）
    for hr in root.xpath(".//hr[following-sibling::*[1][self::h1 or self::h2]]"):
        hr.getparent().remove(hr)
    for bq in root.xpath(".//blockquote"):
        if bq.text_content().strip().startswith("Note:" if LANG == "en" else "注："): bq.set("class", "note")
    for a in root.xpath(".//a[@href]"):
        a.set("class", "xref" if a.get("href").startswith("#") else "ext")
    # 带子列表的列表项（如“主要方法：”）：把引导语包成块，排版时不和子列表分到两页
    for li in root.xpath(".//li[ul or ol]"):
        first = next(c for c in li if c.tag in ("ul", "ol"))
        lead = [c for c in li][: list(li).index(first)]
        if (li.text or "").strip() or lead:
            d = etree.Element("div", {"class": "li-lead"}); d.text = li.text; li.text = None
            for c in lead: li.remove(c); d.append(c)
            li.insert(0, d)
    # 行内代码里的路径允许在“/”后换行（其余不在字母中间断开）
    for c in root.xpath(".//code[not(ancestor::div[@class='labbox'])]"):   # 实验框里的命令保持一整行
        if c.text and "/" in c.text and len(c) == 0:
            segs = c.text.split("/"); c.text = segs[0]
            for s in segs[1:]:
                w = etree.SubElement(c, "span"); w.text = "/"; wb = etree.SubElement(c, "wbr"); wb.tail = s
    # 章标题里的 “Agent Memory” 不在中间断行
    for t in root.xpath(".//h2[@class='chapter']/span[@class='ch-title']"):
        t.text = t.text.replace("Agent Memory", "Agent\u00a0Memory")
    for d in root.xpath(".//div[contains(@class,'answer')]"):
        t = etree.Element("div", {"class": "answer-title"}); t.text = "Suggested answers" if LANG == "en" else "参考答案"; d.insert(0, t)
    # 每章包一层 div.chap，排版时按章定位（自动适配要用），也方便以后按章改样式
    chaps, cur = [], None
    for el in list(root):
        if el.tag == "h2" and "chapter" in (el.get("class") or ""):
            hid = el.get("id")
            lv = FIT["tight"].get(hid, 0)
            cur = etree.Element("div", {"class": "chap" + (f" tight{min(lv, 2)}" if lv else ""), "data-chap": hid}); chaps.append(cur)
        root.remove(el)
        if cur is None: raise SystemExit("正文在第一个一级标题之前还有内容")
        cur.append(el)
    body = "".join(LH.tostring(el, encoding="unicode") for el in chaps)
    note = "".join(LH.tostring(el, encoding="unicode") for el in pre)
    return body, note, heads

# ---------------- 整本 ----------------
def toc_row(cls, href, inner, pages, extra=""):
    pg = pages.get(href, "00")
    return f'<li class="{cls}"><a href="#{href}">{inner}<span class="dots"></span><span class="pg">{pg}</span></a></li>'

def book_html(pages):
    if LANG == "en": return book_html_en(pages)
    figno = [0]; parts = []
    for part in PARTS:
        body, note, heads = render_part(part, figno); parts.append((part, body, note, heads))
    refs = frag(MD.render((BK / "src" / "references.md").read_text(encoding="utf-8")))
    for h in refs.xpath("./h2"): h.tag = "h3"
    for li in refs.xpath(".//li"):      # “Hu et al., 2025” 不拆行
        for node in [li] + list(li):
            for attr in ("text", "tail"):
                v = getattr(node, attr)
                if v: setattr(node, attr, re.sub(r"(\S+) et al\., (\d{4})", "\\1\u00a0et\u00a0al.,\u00a0\\2", v))
    refs_html = "".join(LH.tostring(el, encoding="unicode") for el in refs)
    toc = [toc_row("lv0", "preface", '<span class="t">写在前面</span>', pages)]
    for part, body, note, heads in parts:
        toc.append(toc_row("lv-part", part["id"], f'<span class="t"><span class="lab">{part["label"]}</span>{E(part["title"])}</span>', pages))
        for h in heads:
            if h["level"] == 1:
                toc.append(toc_row("lv1", h["id"], f'<span class="t"><span class="num">{E(h["num"])}</span>{E(h["title"])}</span>', pages))
            elif h["level"] == 2:
                toc.append(toc_row("lv2", h["id"], f'<span class="t">{E(h["label"])}</span>', pages))
            elif h["level"] == 3 and TOC_DEPTH >= 3:
                toc.append(toc_row("lv3", h["id"], f'<span class="t">{E(h["label"])}</span>', pages))
    toc += [toc_row("lv0", "references", '<span class="t">参考资料与延伸阅读</span>', pages), toc_row("lv0", "about", '<span class="t">关于作者</span>', pages)]
    css = (BK / "theme" / "book.css").read_text(encoding="utf-8")
    out = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{E(META['title'])}——{E(META['subtitle'])}（{META['edition']}）</title>
<style>{css}</style>
<script>window.PagedConfig = {{ auto: true, after: (flow) => {{ window.__pages = flow.total; }} }};</script>
<script src="/build/node_modules/pagedjs/dist/paged.polyfill.js"></script></head><body>
<section class="cover" id="cover">
  <p class="edition">{META['edition']}</p>
  <h1>{E(META['title'])}</h1>
  <p class="subtitle">{E(META['subtitle'])}</p>
  <div class="hero"><img src="/build/cache/cover-art.jpg" alt=""></div>
  <div class="byline"><div class="author">{META['author']}<small>著</small></div><div class="pub">LINUX DO · {META['date']}<br>{META['version']}</div></div>
</section>
<section class="front colophon" id="colophon">
  <div class="book-title">{E(META['title'])}——{E(META['subtitle'])}（{META['edition']}）</div>
  <dl>
    <dt>作者</dt><dd>{META['author']}（LINUX DO：<a href="{META['profile']}">{META['handle']}</a>）</dd>
    <dt>版本</dt><dd>{META['version']}　{META['date']}</dd>
    <dt>上篇</dt><dd>首发于 LINUX DO，{PARTS[0]['date']}　<a href="{PARTS[0]['url']}">{PARTS[0]['url'].replace('https://', '')}</a></dd>
    <dt>下篇</dt><dd>首发于 LINUX DO，{PARTS[1]['date']}　<a href="{PARTS[1]['url']}">{PARTS[1]['url'].replace('https://', '')}</a></dd>
  </dl>
  <p>本书由两篇原帖重新整合排版，设计并补充了原帖没有的配套实验，最终合订而成。</p>
  <p>插图由作者设计，借助 AI 绘图工具绘制；文中截图来自所引用的网站与应用，版权归原作者。</p>
  <div class="rule"></div>
  <p>© 2026 {META['author']}。本书正文与插图采用 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans">CC BY-NC-SA 4.0</a>（署名—非商业性使用—相同方式共享 4.0 国际）协议发布：欢迎转载、翻译和改编，请注明作者与出处，不得用于商业用途，改编作品须以相同协议发布。文中截图不适用本协议。勘误与交流请到原帖评论区。</p>
</section>
<section class="front preface" id="preface">
  <h2 class="front-title">写在前面</h2>
  {(BK / 'src' / 'preface.html').read_text(encoding='utf-8')}
</section>
<section class="front toc" id="toc">
  <h2 class="front-title">目　录</h2>
  <ol>{''.join(toc)}</ol>
</section>"""]
    for part, body, note, heads in parts:
        chs = "".join(toc_row("", h["id"], f'<span class="t">{E(h["label"])}</span>', pages) for h in heads if h["level"] == 1)
        out.append(f"""<section class="part-opener" id="{part['id']}">
  <h1 class="po-title"><span class="po-label">{part['label']}</span><span class="po-sep">　</span>{E(part['title'])}</h1>
  <p class="po-desc">{E(part['desc'])}</p>
  <div class="po-rule"></div>
  <ol>{chs}</ol>
  {f'<div class="po-note">{note}</div>' if note else ''}
  <div class="po-meta">原题《{E(part['orig'])}》<br>首发于 LINUX DO，{part['date']}　<a href="{part['url']}">{part['url'].replace('https://', '')}</a></div>
</section>
<section class="part-body" data-part="{part['key']}">{body}</section>""")
    out.append(f"""<section class="back references" id="references"><h2 class="back-title">参考资料与延伸阅读</h2>{refs_html}</section>
<section class="back about" id="about"><h2 class="back-title">关于作者</h2>
  <div class="who"><img src="/build/cache/author.jpg" alt=""><div><div class="name">{META['author']}</div><div class="handle">LINUX DO　<a href="{META['profile']}">@{META['handle']}</a></div></div></div>
  <dl>
    <dt>作者简介</dt><dd>爱好是与大家分享知识、讨论技术，在 LINUX DO 社区持续撰写 AI 前沿方向的科普长文；科研与学习兴趣为多模态大模型、AI Agent 与强化学习</dd>
    <dt>本书原帖</dt><dd><a href="{PARTS[0]['url']}">上篇</a>　·　<a href="{PARTS[1]['url']}">下篇</a></dd>
    <dt>其他文章</dt><dd><a href="{OTHER['url']}">{E(OTHER['title'])}</a></dd>
    <dt>勘误交流</dt><dd>欢迎到原帖评论区留言</dd>
  </dl>
</section>
</body></html>""")
    return "".join(out), [h for _, _, _, hs in parts for h in hs], parts

def book_html_en(pages):
    """英文版整本：结构与中文版一一对应（封面、版权页、前言、目录、篇章页、正文、参考资料、关于作者）"""
    figno = [0]; parts = []
    for part in PARTS:
        body, note, heads = render_part(part, figno); parts.append((part, body, note, heads))
    refs = frag(MD.render((SRC / "references.md").read_text(encoding="utf-8")))
    for h in refs.xpath("./h2"): h.tag = "h3"
    for li in refs.xpath(".//li"):      # “Hu et al., 2025” 不拆行
        for node in [li] + list(li):
            for attr in ("text", "tail"):
                v = getattr(node, attr)
                if v: setattr(node, attr, re.sub(r"(\S+) et al\., (\d{4})", "\\1\u00a0et\u00a0al.,\u00a0\\2", v))
    refs_html = "".join(LH.tostring(el, encoding="unicode") for el in refs)
    toc = [toc_row("lv0", "preface", '<span class="t">Preface</span>', pages)]
    for part, body, note, heads in parts:
        toc.append(toc_row("lv-part", part["id"], f'<span class="t"><span class="lab">{part["label"]}</span>{E(part["title"])}</span>', pages))
        for h in heads:
            if h["level"] == 1:
                toc.append(toc_row("lv1", h["id"], f'<span class="t"><span class="num">{E(h["short"])}</span>{E(h["title"])}</span>', pages))
            elif h["level"] == 2:
                toc.append(toc_row("lv2", h["id"], f'<span class="t">{E(h["label"])}</span>', pages))
            elif h["level"] == 3 and TOC_DEPTH >= 3:
                toc.append(toc_row("lv3", h["id"], f'<span class="t">{E(h["label"])}</span>', pages))
    toc += [toc_row("lv0", "references", '<span class="t">References and Further Reading</span>', pages),
            toc_row("lv0", "about", '<span class="t">About the Author</span>', pages)]
    css = (BK / "theme" / "book.css").read_text(encoding="utf-8") + "\n" + (BK / "theme" / "book.en.css").read_text(encoding="utf-8")
    lic, issues = "https://creativecommons.org/licenses/by-nc-sa/4.0/", "https://github.com/MakiLoop/hello-agent-memory/issues"
    def link(u): return f'<a href="{u}">{u.replace("https://", "")}</a>'
    p1, p2 = PARTS
    out = [f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(META['title'])} {E(META['subtitle'])} ({META['edition']})</title>
<style>{css}</style>
<script>window.PagedConfig = {{ auto: true, after: (flow) => {{ window.__pages = flow.total; }} }};</script>
<script src="/build/node_modules/pagedjs/dist/paged.polyfill.js"></script></head><body>
<section class="cover" id="cover">
  <p class="edition">{META['edition']}</p>
  <h1>{E(META['title'])}</h1>
  <p class="subtitle">{E(META['subtitle'])}</p>
  <div class="hero"><img src="/build/cache/cover-art.jpg" alt=""></div>
  <div class="byline"><div class="author">{META['author']}</div><div class="pub">LINUX DO · {META['date']}<br>{META['version']}</div></div>
</section>
<section class="front colophon" id="colophon">
  <div class="book-title">{E(META['title'])} {E(META['subtitle'])} ({META['edition']})</div>
  <dl>
    <dt>Author</dt><dd>{META['author']} (LINUX DO: <a href="{META['profile']}">{META['handle']}</a>)</dd>
    <dt>Version</dt><dd>{META['version']}&emsp;{META['date']}</dd>
    <dt>Part I</dt><dd>First published in Chinese on LINUX DO, {p1['date']}&emsp;{link(p1['url'])}</dd>
    <dt>Part II</dt><dd>First published in Chinese on LINUX DO, {p2['date']}&emsp;{link(p2['url'])}</dd>
  </dl>
  <p>This book brings the two original forum posts together in one volume, reorganized and typeset, and adds hands-on labs that the posts did not have.</p>

  <p>The illustrations were designed by the author and drawn with the help of AI image tools. The screenshots come from the websites and apps cited, and their copyright belongs to their owners.</p>
  <div class="rule"></div>
  <p>© 2026 {META['author']}. The text and illustrations of this book are released under <a href="{lic}">CC BY-NC-SA 4.0</a> (Attribution-NonCommercial-ShareAlike 4.0 International): you are welcome to share, translate, and adapt them with credit to the author and the source, but not for commercial purposes, and adaptations must be released under the same license. The screenshots are not covered by this license. For errata and discussion, please open an issue on <a href="{issues}">GitHub</a>.</p>
</section>
<section class="front preface" id="preface">
  <h2 class="front-title">Preface</h2>
  {(SRC / 'preface.html').read_text(encoding='utf-8')}
</section>
<section class="front toc" id="toc">
  <h2 class="front-title">Contents</h2>
  <ol>{''.join(toc)}</ol>
</section>"""]
    for part, body, note, heads in parts:
        chs = "".join(toc_row("", h["id"], f'<span class="t">{E(h["label"])}</span>', pages) for h in heads if h["level"] == 1)
        out.append(f"""<section class="part-opener" id="{part['id']}">
  <h1 class="po-title"><span class="po-label">{part['label']}</span><span class="po-sep">: </span>{E(part['title'])}</h1>
  <p class="po-desc">{E(part['desc'])}</p>
  <div class="po-rule"></div>
  <ol>{chs}</ol>
  {f'<div class="po-note">{note}</div>' if note else ''}
  <div class="po-meta">Original post (in Chinese): “{E(part['orig'])}”<br>First published on LINUX DO, {part['date']}&emsp;{link(part['url'])}</div>
</section>
<section class="part-body" data-part="{part['key']}">{body}</section>""")
    out.append(f"""<section class="back references" id="references"><h2 class="back-title">References and Further Reading</h2>{refs_html}</section>
<section class="back about" id="about"><h2 class="back-title">About the Author</h2>
  <div class="who"><img src="/build/cache/author.jpg" alt=""><div><div class="name">{META['author']}</div><div class="handle">LINUX DO&emsp;<a href="{META['profile']}">@{META['handle']}</a></div></div></div>
  <dl>
    <dt>About</dt><dd>Maki enjoys sharing knowledge and discussing technology, and writes long-form explainers on frontier AI topics in the LINUX DO community. Research and study interests: multimodal large models, AI agents, and reinforcement learning.</dd>
    <dt>Original posts</dt><dd><a href="{p1['url']}">Part I</a>&emsp;·&emsp;<a href="{p2['url']}">Part II</a> (in Chinese)</dd>
    <dt>Other writing</dt><dd><a href="{OTHER['url']}">{E(OTHER['title'])}</a> (in Chinese)</dd>
    <dt>Errata</dt><dd>Please open an issue on <a href="{issues}">GitHub</a>.</dd>
  </dl>
</section>
</body></html>""")
    return "".join(out), [h for _, _, _, hs in parts for h in hs], parts

# ---------------- 渲染 ----------------
class Quiet(http.server.SimpleHTTPRequestHandler):
    # Windows 注册表把 .svg 映射成 image/svg，Chromium 不认，这里写死
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".svg": "image/svg+xml", ".css": "text/css", ".js": "text/javascript"}
    def log_message(self, *a): pass
def serve():
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(BK)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd
JS_PAGES = """() => { const r = {}; document.querySelectorAll('.pagedjs_page [id]').forEach(el => { if (r[el.id]) return;
  const p = el.closest('.pagedjs_page'); const pr = p.getBoundingClientRect(), er = el.getBoundingClientRect();
  r[el.id] = [ +p.dataset.pageNumber, er.top - pr.top ]; }); return r; }"""
JS_FINISH = """() => { document.querySelectorAll('.pagedjs_page').forEach(p => {
  if (p.querySelector('h2.chapter, h2.back-title')) p.querySelectorAll('.pagedjs_margin-top-left,.pagedjs_margin-top-right,.pagedjs_margin-top-center').forEach(m => m.style.visibility = 'hidden'); });
  return document.querySelectorAll('.pagedjs_page').length; }"""
JS_LAYOUT = """() => [...document.querySelectorAll('.pagedjs_page')].map(p => {
  const area = p.querySelector('.pagedjs_page_content'), ar = area.getBoundingClientRect();
  let maxB = ar.top;
  area.querySelectorAll('p, li, figure, table, h2, h3, h4, blockquote, .answer, .labbox, hr, pre').forEach(e => {
    const r = e.getBoundingClientRect(); if (r.height > 0) maxB = Math.max(maxB, r.bottom); });
  const figs = [...area.querySelectorAll('figure.fig')].map(f => { const r = f.getBoundingClientRect();
    return { stem: f.querySelector('img').getAttribute('src').split('/').pop().replace('.jpg', ''), shot: f.classList.contains('shot'),
             top: (r.top - ar.top) / ar.height, h: r.height / ar.height }; });
  const c = area.querySelector('.chap');
  return { n: +p.dataset.pageNumber, body: !!area.querySelector('.part-body'), gap: (ar.bottom - maxB) / ar.height, figs,
           chap: c ? c.dataset.chap : null,
           start: !!area.querySelector('h2.chapter, h2.back-title, .part-opener') }; })"""
def render(page, port, htmltext, pdf_path=None, layout=False):
    (BK / "build" / HTMLNAME).write_text(htmltext, encoding="utf-8")
    page.goto(f"http://127.0.0.1:{port}/build/{HTMLNAME}", wait_until="load")
    page.wait_for_function("window.__pages > 0", timeout=240000)
    page.wait_for_timeout(800)
    pages = page.evaluate(JS_PAGES)
    if layout: return pages, page.evaluate(JS_LAYOUT)
    if pdf_path:
        page.evaluate(JS_FINISH)
        page.pdf(path=str(pdf_path), prefer_css_page_size=True, print_background=True)
    return pages

def fit_step(lay):
    """找两种难看的版面并做最小的调整：
    A. 正文页底部空出 20% 以上，是因为下一页顶部那张图放不下 → 把那张图缩小 6%（最小到原大的 76%，到了下限还放不下就恢复原大）；
    B. 章末页只剩一两行（空出 72% 以上）→ 把这一章的段距收紧一点（tight1）；还不行再紧一档（tight2）；
       再不行，把这一章的图都缩小 6%（最小 76%）。
    （试过"缩前一页的图"或"缩本页的图给下一张腾地方"，会连锁挪动、反复不收敛，所以不做。）"""
    ch, img = {}, FIT["img"]
    def cur(f): return ch.get(f["stem"], img.get(f["stem"], 100))
    def room(f, floor): return cur(f) - 6 >= floor
    for i in range(1, len(lay) - 1):
        pg, nx = lay[i], lay[i + 1]
        if not pg["body"]: continue
        if nx["body"] and not nx["start"] and pg["gap"] > .2:
            top = [f for f in nx["figs"] if f["top"] < .3]
            if top and room(top[0], 76): ch[top[0]["stem"]] = cur(top[0]) - 6
        elif (nx["start"] or not nx["body"]) and not pg["start"] and pg["gap"] > .72 and pg["chap"]:
            lv = FIT["tight"].get(pg["chap"], 0)
            if lv < 3: FIT["tight"][pg["chap"]] = lv + 1; ch["tight:" + pg["chap"]] = lv + 1
            if lv >= 2:
                for f in [f for q in lay if q["chap"] == pg["chap"] for f in q["figs"]]:
                    if room(f, 76): ch[f["stem"]] = cur(f) - 6
    img.update({k: v for k, v in ch.items() if not k.startswith("tight:")}); return ch

def main():
    if "--lang" in sys.argv: set_lang(sys.argv[sys.argv.index("--lang") + 1])
    t0 = time.time(); prepare_assets(); QA.mkdir(parents=True, exist_ok=True); (BK / "dist").mkdir(exist_ok=True)
    httpd = serve(); port = httpd.server_address[1]
    with sync_playwright() as p:
        b = p.chromium.launch(); page = b.new_page()
        if "--fit" in sys.argv:
            FIT["img"].clear(); FIT["tight"].clear()
            last = None
            for it in range(16):
                _, lay = render(page, port, book_html({})[0], layout=True)
                ch = fit_step(lay)
                print(f"适配第 {it + 1} 轮：{len(lay)} 页，缩小 {ch or '无'}")
                if not ch or ch == last: break
                last = ch
            # 缩到下限仍然放不下的，缩了也白缩，试着恢复原大；恢复后版面变差（页数变多或出现章末孤行）就保留缩小
            def badness(lay):
                orphan = sum(1 for pg, nx in zip(lay, lay[1:]) if pg["body"] and not pg["start"] and pg["gap"] > .72
                             and (nx["start"] or not nx["body"]))
                return (len(lay), orphan)
            base = badness(lay)
            cands = [f["stem"] for pg, nx in zip(lay, lay[1:]) if pg["body"] and nx["body"] and not nx["start"] and pg["gap"] > .2
                     for f in [f for f in nx["figs"] if f["top"] < .3][:1] if f["stem"] in FIT["img"]]
            for stem in cands:
                keep = FIT["img"].pop(stem)
                _, trial = render(page, port, book_html({})[0], layout=True)
                if badness(trial) <= base:
                    print("恢复原大：", stem); lay, base = trial, badness(trial)
                else:
                    FIT["img"][stem] = keep; print("保留缩小（恢复后版面变差）：", stem)
            FITFILE.write_text(json.dumps({"img": dict(sorted(FIT["img"].items())), "tight": dict(sorted(FIT["tight"].items()))}, ensure_ascii=False, indent=1), encoding="utf-8")
        # 第一遍：页码先用占位，算出每个锚点落在哪一页
        h1, heads, parts = book_html({})
        pos1 = render(page, port, h1)
        pages = {k: v[0] for k, v in pos1.items()}
        # 第二遍：填入真实页码再排一次，导出 PDF
        h2, heads, parts = book_html(pages)
        raw = BK / "build" / RAWNAME
        pos2 = render(page, port, h2, raw)
        b.close()
    httpd.shutdown()
    moved = {k: (pages.get(k), pos2[k][0]) for k in pages if k in pos2 and pages[k] != pos2[k][0]}
    if moved: print("警告：第二遍有锚点换了页（目录页码会不准）", list(moved.items())[:10])
    else: print("目录页码核对：第二遍所有锚点页码与目录一致")
    finalize(raw, pos2, heads, parts)
    print(f"完成，用时 {time.time() - t0:.0f} 秒 → {OUT}")

# ---------------- 书签、元数据、核对 ----------------
def finalize(raw, pos, heads, parts):
    doc = pymupdf.open(raw)
    def dest(i): pg, y = pos[i]; return [pg, {"kind": pymupdf.LINK_GOTO, "page": pg - 1, "to": pymupdf.Point(0, max(0, y * .75 - 14)), "zoom": 0}]
    T = (dict(pre="Preface", toc="Contents", sep=": ", refs="References and Further Reading", about="About the Author") if LANG == "en"
         else dict(pre="写在前面", toc="目录", sep="　", refs="参考资料与延伸阅读", about="关于作者"))
    toc = [[1, T["pre"], *dest("preface")], [1, T["toc"], *dest("toc")]]
    for part, body, note, hs in parts:
        toc.append([1, f"{part['label']}{T['sep']}{part['title']}", *dest(part["id"])])
        for h in hs: toc.append([h["level"] + 1, h["label"], *dest(h["id"])])
    toc += [[1, T["refs"], *dest("references")], [1, T["about"], *dest("about")]]
    doc.set_toc([[lv, t, pg, d] for lv, t, pg, d in toc])
    if LANG == "en":
        doc.set_metadata({"title": f"{META['title']} {META['subtitle']} ({META['edition']})", "author": f"{META['author']} ({META['handle']})",
                          "subject": "The cognitive theory and engineering practice of agent memory", "keywords": "Agent Memory, AI Agent, memory systems, context engineering, LLM",
                          "creator": "books/agent-memory build.py (Paged.js + Chromium)", "producer": "pymupdf"})
    else:
        doc.set_metadata({"title": f"{META['title']}——{META['subtitle']}（{META['edition']}）", "author": f"{META['author']}（{META['handle']}）",
                          "subject": "Agent Memory 的认知理论与工程实践", "keywords": "Agent Memory, AI Agent, 记忆系统, 上下文工程, LLM",
                          "creator": "books/agent-memory build.py (Paged.js + Chromium)", "producer": "pymupdf"})
    try: doc.set_pagemode("UseOutlines")
    except Exception: pass
    doc.save(OUT, garbage=4, deflate=True, deflate_images=False, deflate_fonts=True)
    doc.close()
    # 核对
    d = pymupdf.open(OUT); rep = {"pages": len(d), "size_mb": round(OUT.stat().st_size / 1e6, 1)}
    fonts = {}
    for pg in d:
        for f in pg.get_fonts(full=False): fonts[f[3]] = f[2]
    rep["fonts"] = sorted(set(f"{n}:{t}" for n, t in fonts.items()))
    rep["type3"] = [n for n, t in fonts.items() if t == "Type3"]
    internal = external = broken = 0
    for pg in d:
        for l in pg.get_links():
            if l["kind"] == pymupdf.LINK_URI: external += 1
            elif l["kind"] in (pymupdf.LINK_GOTO, pymupdf.LINK_NAMED): internal += 1
            else: broken += 1
    rep.update(internal_links=internal, external_links=external, other_links=broken, bookmarks=len(d.get_toc()))
    text = "".join(pg.get_text() for pg in d)
    rep["cjk_chars"] = len(re.findall(r"[\u4e00-\u9fff]", text))
    src_text = "".join((SRC / f).read_text(encoding="utf-8") for f in ("part1.md", "part2.md"))
    rep["src_cjk_chars"] = len(re.findall(r"[\u4e00-\u9fff]", src_text))
    if LANG == "en":   # 英文版：数单词；顺便列出 PDF 里残留的中文（应只有原帖标题）
        rep["words"] = len(re.findall(r"[A-Za-z]+", text)); rep["src_words"] = len(re.findall(r"[A-Za-z]+", src_text))
        rep["cjk_runs"] = sorted(set(re.findall(r"[\u4e00-\u9fff][\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]*", text)))[:40]

    json.dump({k: v[0] for k, v in pos.items()}, open(QA / "anchor_pages.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(rep, open(QA / "report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
