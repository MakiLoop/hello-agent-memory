"""文件式记忆：记忆就是几个 Markdown 文件，由 Agent 通过一个很小的记忆工具来改。

参照书中第七章拆解的两个系统：
- Hermes Agent：MEMORY.md 与 USER.md 两个文件，由 Agent 用 memory 工具增、改、删；
  每个文件有字符上限，写满时工具直接报错，Agent 必须当轮合并或删除旧条目；
  会话开始时把两个文件的快照放进 system prompt（附用量百分比），整个会话不再改动。
- Claude Code：MEMORY.md 是一份索引，会话开始时只加载它的前若干行；
  具体内容放在各个主题文件里，用到时再读（索引常驻、详情按需）。
"""
from pathlib import Path

from memlab.lang import EN, T


class MemoryFull(Exception):
    pass


class FileMemory:
    """Hermes 风格：带容量上限的条目式记忆文件。"""

    def __init__(self, root, limits=None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.limits = limits or {"MEMORY.md": 600, "USER.md": 300}
        for name in self.limits:
            (self.root / name).touch()

    def entries(self, target):
        text = (self.root / target).read_text(encoding="utf-8")
        return [l[2:] for l in text.splitlines() if l.startswith("- ")]

    def _save(self, target, entries):
        size = sum(len(e) for e in entries)
        limit = self.limits[target]
        if size > limit:
            raise MemoryFull(T(f"{target} 已满：写入后会达到 {size}/{limit} 字符。请先合并或删除旧条目，再重新写入。",
                               f"{target} is full: this write would bring it to {size}/{limit} characters. Merge or delete old entries first, then write again."))
        (self.root / target).write_text("".join(f"- {e}\n" for e in entries), encoding="utf-8")

    def usage(self, target):
        size = sum(len(e) for e in self.entries(target))
        limit = self.limits[target]
        return f"{size / limit:.0%} — {size:,}/{limit:,}"

    # ---------------- 暴露给模型的工具：只有三个操作 ----------------
    def tool(self, action, target, content=None, old_text=None):
        """返回给模型看的工具结果（字符串）。出错时也返回字符串，让模型自己处理。"""
        es = self.entries(target)
        try:
            if action == "add":
                if not content:
                    return T("错误：add 需要提供 content", "Error: add requires content")
                es.append(content)
            elif action in ("replace", "remove") and not old_text:
                return T(f"错误：{action} 需要提供 old_text，用来找到要{'修改' if action == 'replace' else '删除'}的条目",
                         f"Error: {action} requires old_text to find the entry to {'change' if action == 'replace' else 'delete'}")
            elif action == "replace":
                i = next(i for i, e in enumerate(es) if old_text in e)
                es[i] = content
            elif action == "remove":
                if not any(old_text in e for e in es):
                    raise StopIteration
                es = [e for e in es if old_text not in e]
            else:
                return T(f"错误：不支持的操作 {action}", f"Error: unsupported action {action}")
            self._save(target, es)
        except MemoryFull as e:
            return T(f"错误：{e}", f"Error: {e}")
        except StopIteration:
            return T(f"错误：{target} 里没有包含“{old_text}”的条目", f"Error: {target} has no entry containing “{old_text}”")
        if EN:
            return f"{ {'add': 'Added', 'replace': 'Changed', 'remove': 'Deleted'}[action] }. {target} usage is now {self.usage(target)}; contents:\n" + \
                "\n".join(f"- {e}" for e in self.entries(target))
        return f"已{ {'add': '添加', 'replace': '修改', 'remove': '删除'}[action] }。{target} 当前用量 {self.usage(target)}，内容：\n" + \
            "\n".join(f"- {e}" for e in self.entries(target))

    def snapshot(self):
        """会话开始时放进 system prompt 的快照。"""
        parts = []
        for target in self.limits:
            body = "\n".join(f"- {e}" for e in self.entries(target)) or T("（空）", "(empty)")
            parts.append(f"## {target} [{self.usage(target)}]\n{body}")
        return "\n\n".join(parts)


class IndexedMemory:
    """Claude Code 风格：MEMORY.md 是索引，每行一个主题文件；会话开始时只加载索引的前 max_lines 行。"""

    def __init__(self, root, max_lines=200):
        self.root, self.max_lines = Path(root), max_lines
        self.root.mkdir(parents=True, exist_ok=True)

    def write_topic(self, name, title, body):
        (self.root / name).write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
        index = self.root / "MEMORY.md"
        lines = index.read_text(encoding="utf-8").splitlines() if index.exists() else [T("# 记忆索引", "# Memory index")]
        lines = [l for l in lines if f"({name})" not in l] + [f"- [{title}]({name})"]
        index.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def startup_context(self):
        lines = (self.root / "MEMORY.md").read_text(encoding="utf-8").splitlines()
        return "\n".join(lines[:self.max_lines])

    def read(self, name):
        p = self.root / name
        return p.read_text(encoding="utf-8") if p.exists() and p.suffix == ".md" else T(f"错误：没有记忆文件 {name}", f"Error: no memory file named {name}")

    def everything(self):
        return "\n\n".join(p.read_text(encoding="utf-8") for p in sorted(self.root.glob("*.md")))
