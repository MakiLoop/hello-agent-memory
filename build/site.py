"""把 src/ 生成在线阅读站（VitePress）的页面：每章一页，书内跳转改成站内链接，图片加编号和图题。

用法：python build/site.py && npm --prefix site run build   （本地预览：npm --prefix site run dev）
只用 Python 标准库，方便在 GitHub Actions 里跑。生成的页面不进 git（见 .gitignore）。
"""
import re, json, shutil, sys
from pathlib import Path

BK = Path(__file__).resolve().parents[1]
SRC, SITE = BK / "src", BK / "site"
REPO = "https://github.com/MakiLoop/hello-agent-memory"
TAGLINE = "一份系统介绍 Agent 记忆的中文学习指南：从认知原理到工程框架，从系统拆解到评价与设计"
NUM = "一二三四五六七八九十"
PARTS = [
    dict(key="p1", dir="part1", file="part1.md", label="上篇", title="认知科学与理论基础",
         desc="Agent Memory 的思想起源、四类记忆、记忆与上下文、上下文工程",
         orig="科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（上）", url="https://linux.do/t/topic/3236449", date="2026-11-24"),
    dict(key="p2", dir="part2", file="part2.md", label="下篇", title="工程实践与系统设计",
         desc="记忆系统的通用架构、三条数据流、记忆与上下文的交接、典型系统拆解与设计原则",
         orig="【完结篇】科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（下）", url="https://linux.do/t/topic/3312539", date="2026-12-06"),
]

def split_part(part):
    """按一级标题切成章，返回 (导语, [章])；每章 = dict(id, slug, label, title, lines)"""
    lines = (SRC / part["file"]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    intro, chaps, cur, c = [], [], None, 0
    for ln in lines:
        m = re.match(r"^# (.+)$", ln)
        if m:
            t = m.group(1).strip()
            mm = re.match(rf"^([{NUM}]+)、\s*(.*)$", t)
            if mm: c += 1; cur = dict(id=f"{part['key']}-c{c}", slug=f"c{NUM.index(mm.group(1)) + 1}", label=f"第{mm.group(1)}章", title=mm.group(2))   # 网址用全书章号，如 /part2/c3
            elif t.startswith("前言"): cur = dict(id=f"{part['key']}-preface", slug="preface", label="", title="前言")
            elif t.startswith("写在最后"): cur = dict(id=f"{part['key']}-afterword", slug="afterword", label="", title="写在最后")
            else: sys.exit(f"不认识的一级标题：{t}")
            cur["lines"] = []; chaps.append(cur); continue
        (cur["lines"] if cur else intro).append(ln)
    return intro, chaps

BASE_URL = "https://makiloop.github.io/hello-agent-memory"
EXTRA_DIRS = ("guide", "labs")     # 学习资料与配套实验：仓库里的 README 和 md 原样搬进网站


def site_path(rel):
    """仓库里的相对路径 → 网站路径；不是要发布的页面时返回 None。"""
    rel = rel.strip("/")
    parts = rel.split("/")
    if parts[0] not in EXTRA_DIRS or rel.endswith(".en.md"):   # 英文说明只在 GitHub 上看，网站只有中文
        return None
    if rel in EXTRA_DIRS or rel.endswith("README.md") and len(parts) == 2:
        return f"/{parts[0]}/"
    if parts[0] == "guide" and len(parts) == 2 and rel.endswith(".md"):
        return f"/guide/{parts[1][:-3]}"
    if parts[0] == "labs" and len(parts) >= 2 and (BK / rel).is_dir() and (BK / rel / "run.py").exists():
        return f"/labs/{parts[1]}"
    if parts[0] == "labs" and len(parts) == 3 and parts[2] == "README.md":
        return f"/labs/{parts[1]}"
    return None


def rewrite_links(text, src_rel):
    """把文档里的链接改成网站上能用的：书中章节 → 站内地址；本站页面 → 站内地址；代码文件 → GitHub。"""
    import posixpath
    def sub(m):
        label, url = m.group(1), m.group(2)
        if url.startswith(BASE_URL):
            return f"[{label}]({url[len(BASE_URL):] or '/'})"
        if re.match(r"^(https?:|mailto:|#)", url):
            return m.group(0)
        path, _, frag = url.partition("#")
        target = posixpath.normpath(posixpath.join(posixpath.dirname(src_rel), path))
        sp = site_path(target)
        if sp:
            return f"[{label}]({sp}{'#' + frag if frag else ''})"
        kind = "tree" if (BK / target).is_dir() else "blob"
        return f"[{label}]({REPO}/{kind}/main/{target})"
    return re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", sub, text)


def extras():
    """复制学习资料与配套实验的文档到网站，返回侧边栏条目。"""
    groups = []
    for d in EXTRA_DIRS:
        shutil.rmtree(SITE / d, ignore_errors=True)
        (SITE / d).mkdir(parents=True)
    guide_items = []
    for f in sorted(p for p in (BK / "guide").glob("*.md") if not p.name.endswith(".en.md")):
        rel = f"guide/{f.name}"
        name = "index" if f.name == "README.md" else f.stem
        text = rewrite_links(f.read_text(encoding="utf-8"), rel)
        (SITE / "guide" / f"{name}.md").write_text(text, encoding="utf-8")
        if name != "index":
            guide_items.append({"text": re.search(r"^# (.+)$", text, re.M).group(1), "link": f"/guide/{name}"})
    order = {"systems": 0, "choosing": 1, "glossary": 2, "reading-path": 3}
    guide_items.sort(key=lambda x: order.get(x["link"].split("/")[-1], 9))
    lab_items = []
    (SITE / "labs" / "index.md").write_text(rewrite_links((BK / "labs" / "README.md").read_text(encoding="utf-8"), "labs/README.md"), encoding="utf-8")
    for lab in sorted(p for p in (BK / "labs").iterdir() if (p / "README.md").exists() and (p / "run.py").exists()):
        rel = f"labs/{lab.name}/README.md"
        text = rewrite_links((lab / "README.md").read_text(encoding="utf-8"), rel)
        (SITE / "labs" / f"{lab.name}.md").write_text(text, encoding="utf-8")
        lab_items.append({"text": re.search(r"^# (.+)$", text, re.M).group(1), "link": f"/labs/{lab.name}"})
    groups.append({"text": "动手实验", "link": "/labs/", "collapsed": False, "items": lab_items})
    groups.append({"text": "学习资料", "link": "/guide/", "collapsed": False, "items": guide_items})
    return groups


# ---------------- 英文版（站点 /en/ 下，结构与中文版一一对应） ----------------
# 中文版的页面、侧栏、图片一个都不碰；英文版只写 site/en/、site/public/figures/en/ 和 sidebar.en.json。
SRC_EN = SRC / "en"
TAGLINE_EN = "A systematic guide to agent memory: from cognitive principles to an engineering framework, from dissecting real systems to evaluation and design"
PARTS_EN = [
    dict(key="p1", dir="part1", file="part1.md", label="Part I", title="Cognitive Science and Theoretical Foundations",
         desc="The origins of agent memory, the four types of memory, memory and context, and context engineering",
         orig="科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（上）", url="https://linux.do/t/topic/3236449", date="November 24, 2026"),
    dict(key="p2", dir="part2", file="part2.md", label="Part II", title="Engineering Practice and System Design",
         desc="The general architecture of memory systems, the three data flows, the memory–context handoff, representative systems, and design principles",
         orig="【完结篇】科普向｜AI 如何拥有记忆？——一文了解 Agent Memory 的体系与原理（下）", url="https://linux.do/t/topic/3312539", date="December 6, 2026"),
]


def split_part_en(part):
    """英文版按一级标题切章：# 1. Title / # Introduction / # Afterword"""
    lines = (SRC_EN / part["file"]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    intro, chaps, cur, c = [], [], None, 0
    for ln in lines:
        m = re.match(r"^# (.+)$", ln)
        if m:
            t = m.group(1).strip()
            mm = re.match(r"^(\d+)\.\s+(.*)$", t)
            if mm: c += 1; n = mm.group(1); cur = dict(id=f"{part['key']}-c{c}", slug=f"c{n}", label=f"{n}.", title=mm.group(2), h1=f"Chapter {n}: {mm.group(2)}")
            elif t == "Introduction": cur = dict(id=f"{part['key']}-preface", slug="preface", label="", title=t, h1=t)
            elif t == "Afterword": cur = dict(id=f"{part['key']}-afterword", slug="afterword", label="", title=t, h1=t)
            else: sys.exit(f"不认识的一级标题：{t}")
            cur["lines"] = []; chaps.append(cur); continue
        (cur["lines"] if cur else intro).append(ln)
    return intro, chaps


def site_path_en(rel):
    """仓库里英文文档的相对路径 → 英文站路径；不是英文页面时返回 None。"""
    rel = rel.strip("/")
    parts = rel.split("/")
    if parts[0] not in EXTRA_DIRS:
        return None
    if rel in EXTRA_DIRS or (len(parts) == 2 and parts[1] == "README.en.md"):
        return f"/en/{parts[0]}/"
    if parts[0] == "guide" and len(parts) == 2 and rel.endswith(".en.md"):
        return f"/en/guide/{parts[1][:-6]}"
    if parts[0] == "labs" and len(parts) >= 2 and (BK / rel).is_dir() and (BK / rel / "run.py").exists():
        return f"/en/labs/{parts[1]}"
    if parts[0] == "labs" and len(parts) == 3 and parts[2] == "README.en.md":
        return f"/en/labs/{parts[1]}"
    return None


def rewrite_links_en(text, src_rel):
    """英文文档里的链接：在线阅读站 → 站内地址；英文文档 → 英文页面；中文文档 → 中文页面；代码文件 → GitHub。"""
    import posixpath
    def sub(m):
        label, url = m.group(1), m.group(2)
        if url.startswith(BASE_URL):
            return f"[{label}]({url[len(BASE_URL):] or '/'})"
        if re.match(r"^(https?:|mailto:|#)", url):
            return m.group(0)
        path, _, frag = url.partition("#")
        target = posixpath.normpath(posixpath.join(posixpath.dirname(src_rel), path))
        sp = site_path_en(target) or site_path(target)
        if sp:
            return f"[{label}]({sp}{'#' + frag if frag else ''})"
        kind = "tree" if (BK / target).is_dir() else "blob"
        return f"[{label}]({REPO}/{kind}/main/{target})"
    return re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", sub, text)


def extras_en():
    """英文版的学习资料与配套实验页面（仓库里的 *.en.md），返回侧栏条目。"""
    groups = []
    for d in EXTRA_DIRS:
        shutil.rmtree(SITE / "en" / d, ignore_errors=True)
        (SITE / "en" / d).mkdir(parents=True)
    guide_items = []
    for f in sorted((BK / "guide").glob("*.en.md")):
        rel = f"guide/{f.name}"
        stem = f.name[:-6]
        name = "index" if stem == "README" else stem
        text = rewrite_links_en(f.read_text(encoding="utf-8"), rel)
        (SITE / "en" / "guide" / f"{name}.md").write_text(text, encoding="utf-8")
        if name != "index":
            guide_items.append({"text": re.search(r"^# (.+)$", text, re.M).group(1), "link": f"/en/guide/{name}"})
    order = {"systems": 0, "choosing": 1, "glossary": 2, "reading-path": 3}
    guide_items.sort(key=lambda x: order.get(x["link"].split("/")[-1], 9))
    lab_items = []
    (SITE / "en" / "labs" / "index.md").write_text(rewrite_links_en((BK / "labs" / "README.en.md").read_text(encoding="utf-8"), "labs/README.en.md"), encoding="utf-8")
    for lab in sorted(p for p in (BK / "labs").iterdir() if (p / "README.en.md").exists() and (p / "run.py").exists()):
        rel = f"labs/{lab.name}/README.en.md"
        text = rewrite_links_en((lab / "README.en.md").read_text(encoding="utf-8"), rel)
        (SITE / "en" / "labs" / f"{lab.name}.md").write_text(text, encoding="utf-8")
        lab_items.append({"text": re.search(r"^# (.+)$", text, re.M).group(1), "link": f"/en/labs/{lab.name}"})
    groups.append({"text": "Hands-on Labs", "link": "/en/labs/", "collapsed": False, "items": lab_items})
    groups.append({"text": "Study Guides", "link": "/en/guide/", "collapsed": False, "items": guide_items})
    return groups


def main_en():
    EN = SITE / "en"
    for d in ("part1", "part2"): shutil.rmtree(EN / d, ignore_errors=True)
    EN.mkdir(exist_ok=True)
    figs = SITE / "public" / "figures" / "en"
    shutil.rmtree(figs, ignore_errors=True); figs.mkdir(parents=True)
    for f in (BK / "assets" / "en").glob("*.jpg"): shutil.copy2(f, figs / f.name)

    page_of, parts = {"part-1": "/en/part1/", "part-2": "/en/part2/", "preface": "/en/preface", "references": "/en/references"}, []
    whole_page = set(page_of)
    for part in PARTS_EN:
        intro, chaps = split_part_en(part)
        for ch in chaps:
            path = f"/en/{part['dir']}/{ch['slug']}"; page_of[ch["id"]] = path; whole_page.add(ch["id"])
            s = t = 0; out = []
            for ln in ch["lines"]:
                m2 = re.match(r"^## (\d+\.\d+\s.*)$", ln); m3 = re.match(r"^### (.+)$", ln)
                if m2: s += 1; t = 0; hid = f"{ch['id']}-s{s}"; page_of[hid] = path; out.append(f"## {m2.group(1).strip()} {{#{hid}}}"); continue
                if m3: t += 1; hid = f"{ch['id']}-s{s}-t{t}"; page_of[hid] = path; out.append(f"### {m3.group(1).strip()} {{#{hid}}}"); continue
                out.append(ln)
            ch["lines"] = out
        parts.append((part, intro, chaps))

    def links(text):
        def sub(m):
            a = m.group(2)
            if a not in page_of: sys.exit(f"英文版书内链接找不到落点：#{a}")
            p = page_of[a]
            return f"]({p})" if a in whole_page else f"]({p}#{a})"
        return re.sub(r"\]\((#)([\w-]+)\)", sub, text)

    def q(s): return json.dumps(s, ensure_ascii=False)     # YAML 里带冒号的字符串要加引号
    fig, missing, sidebar = 0, [], [{"text": "Preface", "link": "/en/preface"}]
    for part, intro, chaps in parts:
        d = EN / part["dir"]; d.mkdir(parents=True, exist_ok=True)
        idx = [f"# {part['label']}: {part['title']} {{#part-{part['key'][1]}}}", "", f"> {part['desc']}", ""]
        idx += [f"- [{ch['h1']}](/en/{part['dir']}/{ch['slug']})" for ch in chaps]
        note = "\n".join(intro).strip()
        if note: idx += ["", links(note)]
        idx += ["", f"Originally published in Chinese on LINUX DO as [“{part['orig']}”]({part['url']}), {part['date']}."]
        (d / "index.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
        items = []
        for ch in chaps:
            body = []
            for ln in ch["lines"]:
                m = re.match(r"^(\s*>?\s*)!\[(.*?)\]\((?:\.\./)+assets/([^)]+)\)\s*$", ln)
                if m:
                    fig += 1; cap = m.group(2); src = ""; file = m.group(3)
                    mm = re.match(r"^(.*?)\s*\((Source: [^)]+|Screenshot by the author)\)$", cap)
                    if mm: cap, src = mm.group(1), mm.group(2)
                    if file.startswith("en/") and not (BK / "assets" / file).exists():
                        missing.append(file); file = file[3:]          # 英文插图还没做好时先用中文图占位
                    body.append(f"{m.group(1)}![{cap}](/figures/{file})")
                    body.append(f"{m.group(1)}<p class=\"fig-cap\"><span>Figure {fig}</span>{cap}" + (f"<small>{src}</small>" if src else "") + "</p>")
                    continue
                ln = re.sub(r"^::: answer\b", "::: details", ln)
                ln = re.sub(r"^::: lab (\S+) (.+)$", r"::: tip Lab \1 · \2", ln)     # 正文里的动手实验框
                ln = re.sub(re.escape(REPO) + r"/(?:blob|tree)/main/labs/README\.en\.md", "/en/labs/", ln)
                ln = re.sub(re.escape(REPO) + r"/(?:blob|tree)/main/labs/([\w-]+)(?:/README\.en\.md)?", r"/en/labs/\1", ln)
                body.append(ln)
            head = f"# {ch['h1']} {{#{ch['id']}}}"
            fm = f"---\ntitle: {q(ch['h1'])}\n---\n\n"
            (d / f"{ch['slug']}.md").write_text(fm + head + "\n\n" + links("\n".join(body)).strip() + "\n", encoding="utf-8")
            entry = {"text": f"{(ch['label'] + ' ') if ch['label'] else ''}{ch['title']}", "link": f"/en/{part['dir']}/{ch['slug']}"}
            secs = [m for m in (re.match(r"^## (.+?) \{#([\w-]+)\}$", ln) for ln in ch["lines"]) if m]
            if secs:
                entry.update(collapsed=True, items=[{"text": m.group(1), "link": f"/en/{part['dir']}/{ch['slug']}#{m.group(2)}"} for m in secs])
            items.append(entry)
        sidebar.append({"text": f"{part['label']}: {part['title']}", "link": f"/en/{part['dir']}/", "collapsed": False, "items": items})
    sidebar.append({"text": "References and Further Reading", "link": "/en/references"})
    sidebar += extras_en()

    pre = (SRC_EN / "preface.html").read_text(encoding="utf-8")
    pre = re.sub(r"<!--.*?-->", "", pre, flags=re.S).strip()
    (EN / "preface.md").write_text("# Preface\n\n" + pre + "\n", encoding="utf-8")
    refs = (SRC_EN / "references.md").read_text(encoding="utf-8")
    (EN / "references.md").write_text("# References and Further Reading\n\n" + refs.strip() + "\n", encoding="utf-8")
    toc = []
    for part, intro, chaps in parts:
        toc.append(f"\n### [{part['label']}: {part['title']}](/en/{part['dir']}/)\n")
        toc += [f"- [{(ch['label'] + ' ') if ch['label'] else ''}{ch['title']}](/en/{part['dir']}/{ch['slug']})" for ch in chaps]
    home = f"""---
layout: home
hero:
  name: {q("How Does AI Remember?")}
  text: {q("Agent Memory: From Cognitive Principles to System Design")}
  tagline: {q(TAGLINE_EN)}
  image:
    src: /cover-art.png
    alt: Cover illustration
  actions:
    - theme: brand
      text: Start reading
      link: /en/preface
    - theme: alt
      text: Download PDF
      link: {REPO}/releases/latest
    - theme: alt
      text: GitHub
      link: {REPO}
---

<script setup>
import {{ withBase }} from 'vitepress'
</script>

<div class="home-video">

## Intro video

<video controls preload="metadata" playsinline :poster="withBase('/video/promo-en-poster.jpg')">
  <source :src="withBase('/video/promo-en-1080p.mp4')" type="video/mp4">
</video>

1:42 · [中文版介绍视频](/)

</div>

<div class="home-toc">

## Contents

- [Preface](/en/preface)
{chr(10).join(toc)}
- [References and Further Reading](/en/references)

</div>
"""
    (EN / "index.md").write_text(home, encoding="utf-8")
    (SITE / ".vitepress" / "sidebar.en.json").write_text(json.dumps(sidebar, ensure_ascii=False, indent=1), encoding="utf-8")
    if missing: print("英文插图暂缺、用中文图占位：", " ".join(sorted(set(missing))))
    print(f"英文版：生成 {sum(len(c) for _, _, c in parts)} 章、{fig} 幅图，书内锚点 {len(page_of)} 个")


def main():
    for d in ("part1", "part2"): shutil.rmtree(SITE / d, ignore_errors=True)
    (SITE / "public" / "figures").mkdir(parents=True, exist_ok=True)
    for f in (BK / "assets").glob("*.jpg"): shutil.copy2(f, SITE / "public" / "figures" / f.name)
    shutil.copy2(BK / "assets" / "author.png", SITE / "public" / "figures" / "author.png")
    shutil.copy2(BK / "theme" / "cover-art.png", SITE / "public" / "cover-art.png")
    # 分享卡片用的预览图（论坛、X、微信里贴在线站链接时显示），与仓库的 Social preview 是同一张
    shutil.copy2(BK / "docs" / "images" / "social-preview.png", SITE / "public" / "og-image.png")
    shutil.copy2(BK / "docs" / "images" / "cover.png", SITE / "public" / "cover.png")

    # 第一遍：切章、编号标题，记下每个锚点落在哪一页
    page_of, parts = {"part-1": "/part1/", "part-2": "/part2/", "preface": "/preface", "references": "/references"}, []
    whole_page = set(page_of)          # 指向整页（篇、章）的锚点，链接不带 #
    for part in PARTS:
        intro, chaps = split_part(part)
        for ch in chaps:
            path = f"/{part['dir']}/{ch['slug']}"; page_of[ch["id"]] = path; whole_page.add(ch["id"])
            s = t = 0; out = []
            for ln in ch["lines"]:
                m2 = re.match(r"^## (（[一二三四五六七八九十]+）.*)$", ln); m3 = re.match(r"^### (.+)$", ln)
                if m2: s += 1; t = 0; hid = f"{ch['id']}-s{s}"; page_of[hid] = path; out.append(f"## {m2.group(1).strip()} {{#{hid}}}"); continue
                if m3: t += 1; hid = f"{ch['id']}-s{s}-t{t}"; page_of[hid] = path; out.append(f"### {m3.group(1).strip()} {{#{hid}}}"); continue
                out.append(ln)
            ch["lines"] = out
        parts.append((part, intro, chaps))

    def links(text):
        def sub(m):
            a = m.group(2)
            if a not in page_of: sys.exit(f"书内链接找不到落点：#{a}")
            p = page_of[a]
            return f"]({p})" if a in whole_page else f"]({p}#{a})"
        return re.sub(r"\]\((#)([\w-]+)\)", sub, text)

    # 第二遍：写页面
    fig, sidebar = 0, [{"text": "写在前面", "link": "/preface"}]
    for part, intro, chaps in parts:
        d = SITE / part["dir"]; d.mkdir(parents=True, exist_ok=True)
        idx = [f"# {part['label']}　{part['title']} {{#part-{part['key'][1]}}}", "", f"> {part['desc']}", ""]
        idx += [f"- [{(ch['label'] + '　') if ch['label'] else ''}{ch['title']}](/{part['dir']}/{ch['slug']})" for ch in chaps]
        note = "\n".join(intro).strip()
        if note: idx += ["", links(note)]
        idx += ["", f"原题[《{part['orig']}》]({part['url']})，首发于 LINUX DO，{part['date']}。"]
        (d / "index.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
        items = []
        for ch in chaps:
            body = []
            for ln in ch["lines"]:
                m = re.match(r"^(\s*>?\s*)!\[(.*?)\]\(\.\./assets/([^)]+)\)\s*$", ln)
                if m:
                    fig += 1; cap = m.group(2); src = ""
                    mm = re.match(r"^(.*?)（(图源：[^）]+|作者截图)）$", cap)
                    if mm: cap, src = mm.group(1), mm.group(2)
                    body.append(f"{m.group(1)}![{cap}](/figures/{m.group(3)})")
                    body.append(f"{m.group(1)}<p class=\"fig-cap\"><span>图 {fig}</span>{cap}" + (f"<small>{src}</small>" if src else "") + "</p>")
                    continue
                ln = re.sub(r"^::: answer\b", "::: details", ln)
                ln = re.sub(r"^::: lab (\S+) (.+)$", r"::: tip 动手实验 \1｜\2", ln)     # 正文里的动手实验框
                ln = ln.replace(REPO + "/tree/main/labs/", "/labs/").replace(REPO + "/tree/main/labs)", "/labs/)")
                body.append(ln)
            head = f"# {(ch['label'] + '　') if ch['label'] else ''}{ch['title']} {{#{ch['id']}}}"
            fm = f"---\ntitle: {(ch['label'] + ' ') if ch['label'] else ''}{ch['title']}\n---\n\n"
            (d / f"{ch['slug']}.md").write_text(fm + head + "\n\n" + links("\n".join(body)).strip() + "\n", encoding="utf-8")
            entry = {"text": f"{(ch['label'] + ' ') if ch['label'] else ''}{ch['title']}", "link": f"/{part['dir']}/{ch['slug']}"}
            secs = [m for m in (re.match(r"^## (.+?) \{#([\w-]+)\}$", ln) for ln in ch["lines"]) if m]
            if secs:   # 小节默认收起；电脑上鼠标停在章名上时展开（见 site/.vitepress/theme/index.ts）
                entry.update(collapsed=True, items=[{"text": m.group(1), "link": f"/{part['dir']}/{ch['slug']}#{m.group(2)}"} for m in secs])
            items.append(entry)
        sidebar.append({"text": f"{part['label']}　{part['title']}", "link": f"/{part['dir']}/", "collapsed": False, "items": items})
    sidebar.append({"text": "参考资料与延伸阅读", "link": "/references"})
    sidebar += extras()

    # 写在前面、参考资料、首页
    pre = (SRC / "preface.html").read_text(encoding="utf-8")
    pre = re.sub(r"<!--.*?-->", "", pre, flags=re.S).strip()
    (SITE / "preface.md").write_text("# 写在前面\n\n" + pre + "\n", encoding="utf-8")
    refs = (SRC / "references.md").read_text(encoding="utf-8")
    (SITE / "references.md").write_text("# 参考资料与延伸阅读\n\n" + refs.strip() + "\n", encoding="utf-8")
    toc = []
    for part, intro, chaps in parts:
        toc.append(f"\n### [{part['label']}　{part['title']}](/{part['dir']}/)\n")
        toc += [f"- [{(ch['label'] + '　') if ch['label'] else ''}{ch['title']}](/{part['dir']}/{ch['slug']})" for ch in chaps]
    home = f"""---
layout: home
hero:
  name: AI 如何拥有记忆？
  text: Agent Memory：从认知原理到系统设计
  tagline: {TAGLINE}
  image:
    src: /cover-art.png
    alt: 封面插画
  actions:
    - theme: brand
      text: 开始阅读
      link: /preface
    - theme: alt
      text: 下载 PDF
      link: {REPO}/releases/latest
    - theme: alt
      text: GitHub
      link: {REPO}
---

<script setup>
import {{ withBase }} from 'vitepress'
</script>

<div class="home-video">

## 介绍视频

<video controls preload="metadata" playsinline :poster="withBase('/video/promo-zh-poster.jpg')">
  <source :src="withBase('/video/promo-zh-1080p.mp4')" type="video/mp4">
</video>

1 分 42 秒 · [English version](/en/)

</div>

<div class="home-toc">

## 目录

- [写在前面](/preface)
{chr(10).join(toc)}
- [参考资料与延伸阅读](/references)

</div>
"""
    (SITE / "index.md").write_text(home, encoding="utf-8")
    (SITE / ".vitepress" / "sidebar.json").write_text(json.dumps(sidebar, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"生成 {sum(len(c) for _, _, c in parts)} 章、{fig} 幅图，书内锚点 {len(page_of)} 个")
    main_en()

if __name__ == "__main__":
    main()
