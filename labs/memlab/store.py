"""存储与索引（Store & Index）：存放记忆的仓库，本身不做判断。

- 记忆存在 SQLite 里（默认在内存中，也可以传文件路径持久化）；
- 每条记忆都带元数据：作用域（user_id、project）、时间、来源、是否有效；
- 关键词索引用 BM25，只收录“有效”的记忆；
- 所有改动都记进操作日志，方便追溯和回滚（对应书中“记忆管理器还承担治理”）。
"""
import sqlite3
import threading
from dataclasses import dataclass, field, asdict
from datetime import datetime

from .lang import T
from .text import BM25

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    project TEXT,                 -- NULL 表示对该用户的所有项目都有效
    kind TEXT NOT NULL,           -- preference 偏好 / fact 事实 / lesson 经历 / rule 归纳出的规则
    content TEXT NOT NULL,
    importance REAL DEFAULT 5,    -- 1～10
    tags TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    source TEXT,                  -- 来自哪次会话的哪一轮
    expires_at TEXT,              -- 到期后由维护流标记失效
    valid INTEGER DEFAULT 1,
    invalid_at TEXT,
    invalid_reason TEXT,
    superseded_by INTEGER,
    last_accessed TEXT,
    access_count INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT, op TEXT, memory_id INTEGER, detail TEXT
);
"""


def parse_time(s):
    return datetime.fromisoformat(s) if isinstance(s, str) else s


@dataclass
class Memory:
    content: str
    kind: str = "fact"
    user_id: str = "default"
    project: str = None
    importance: float = 5
    tags: list = field(default_factory=list)
    created_at: str = None
    source: str = None
    expires_at: str = None
    valid: bool = True
    invalid_at: str = None
    invalid_reason: str = None
    superseded_by: int = None
    last_accessed: str = None
    access_count: int = 0
    id: int = None

    @property
    def scope(self):
        return f"{self.user_id}/{self.project or '*'}"

    def short(self):
        flag = "" if self.valid else T(f"（已失效：{self.invalid_reason}）", f" (invalidated: {self.invalid_reason})")
        return f"#{self.id} [{self.kind}] {self.content}{flag}"


class Store:
    def __init__(self, path=":memory:"):
        # 实验 5 会在多个线程里同时检索，所以允许跨线程使用连接，并用一把锁串行化所有读写
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.db.executescript(SCHEMA)
        self.index = BM25()
        for m in self.all(include_invalid=False):
            self.index.add(m.id, self._index_text(m))

    @staticmethod
    def _index_text(m):
        return f"{m.content} {' '.join(m.tags)}"

    def _ex(self, sql, params=()):
        with self.lock:
            return self.db.execute(sql, params).fetchall() if sql.lstrip().upper().startswith("SELECT") else self.db.execute(sql, params)

    def _row(self, r):
        d = dict(r)
        d["valid"] = bool(d["valid"])
        d["tags"] = [t for t in (d["tags"] or "").split(",") if t]
        return Memory(**d)

    # ---- 写 ----
    def add(self, m: Memory, at=None):
        d = asdict(m)
        d.pop("id")
        d["tags"] = ",".join(m.tags)
        d["valid"] = int(m.valid)
        cols = ", ".join(d)
        cur = self._ex(f"INSERT INTO memories ({cols}) VALUES ({', '.join('?' * len(d))})", list(d.values()))
        m.id = cur.lastrowid
        if m.valid:
            self.index.add(m.id, self._index_text(m))
        self.log("ADD", m.id, m.content, at or m.created_at)
        return m.id

    def update(self, mem_id, at=None, op="UPDATE", detail="", **fields):
        if "tags" in fields:
            fields["tags"] = ",".join(fields["tags"])
        sets = ", ".join(f"{k} = ?" for k in fields)
        self._ex(f"UPDATE memories SET {sets} WHERE id = ?", [*fields.values(), mem_id])
        m = self.get(mem_id)
        if m.valid:
            self.index.add(m.id, self._index_text(m))
        else:
            self.index.remove(m.id)
        if op:
            self.log(op, mem_id, detail or str(fields), at)

    def invalidate(self, mem_id, at, reason, superseded_by=None):
        """失效而不删除：检索时默认过滤掉，但仍保留，便于追溯、也避免误判后无法恢复。"""
        self.update(mem_id, at=at, op="INVALIDATE", detail=reason,
                    valid=0, invalid_at=at, invalid_reason=reason, superseded_by=superseded_by)

    def delete(self, mem_id, at, reason):
        """真删：只用于用户要求删除、或本来就记错的情况。日志里只留下“删了哪一条、为什么”。"""
        self._ex("DELETE FROM memories WHERE id = ?", [mem_id])
        self.index.remove(mem_id)
        self.log("DELETE", mem_id, reason, at)

    def touch(self, mem_id, at):
        self._ex("UPDATE memories SET last_accessed = ?, access_count = access_count + 1 WHERE id = ?", [at, mem_id])

    def log(self, op, mem_id, detail, at):
        self._ex("INSERT INTO log (at, op, memory_id, detail) VALUES (?, ?, ?, ?)", [at, op, mem_id, detail])

    # ---- 读 ----
    def get(self, mem_id):
        rows = self._ex("SELECT * FROM memories WHERE id = ?", [mem_id])
        return self._row(rows[0]) if rows else None

    def all(self, include_invalid=True):
        sql = "SELECT * FROM memories" + ("" if include_invalid else " WHERE valid = 1") + " ORDER BY id"
        return [self._row(r) for r in self._ex(sql)]

    def in_scope(self, user_id, project=None, include_invalid=False):
        """作用域过滤：同一用户的、对当前项目有效的记忆（project 为空的记忆对所有项目有效）。"""
        sql = "SELECT * FROM memories WHERE user_id = ? AND (project IS NULL OR project = ?)"
        if not include_invalid:
            sql += " AND valid = 1"
        return [self._row(r) for r in self._ex(sql + " ORDER BY id", [user_id, project])]

    def history(self):
        return [dict(r) for r in self._ex("SELECT * FROM log ORDER BY id")]
