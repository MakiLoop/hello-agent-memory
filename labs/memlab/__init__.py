"""memlab：一个最小的 Agent 记忆系统，配合《AI 如何拥有记忆？》的实验使用。

按书中下篇第三章的四个组件组织：
    writer.py     记忆写入器（模型判断值不值得记、提炼成记忆）
    store.py      存储与索引（SQLite + BM25 + 元数据 + 操作日志）
    manager.py    记忆管理器（模型比对新旧记忆；后台失效、合并、遗忘、容量上限）
    retriever.py  记忆检索器（模型改写查询 → 作用域过滤 → 召回 → 模型打相关分 → 排序 → 阈值）
另外：
    handoff.py    记忆与上下文的交接（三种注入位置）
    system.py     把四个组件串成三条数据流
    text.py       分词与 BM25
    llm.py        大模型接入：真实模式与回放模式

只依赖 Python 标准库（3.10+）。
"""
from .store import Memory, Store
from .writer import Candidate, Writer
from .manager import Manager
from .retriever import Hit, Retriever
from .system import MemorySystem
from . import handoff, llm, text

__all__ = ["Memory", "Store", "Candidate", "Writer", "Manager", "Hit", "Retriever", "MemorySystem", "handoff", "llm", "text"]
