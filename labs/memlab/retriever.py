"""记忆检索器（Retriever）：在记忆系统的出口，把当前的需要转成查询，召回、排序、筛选出最相关的记忆。

对应书中输出流的 2～4 步：
    构造查询（模型把问题改写成关键词，补上同义说法）
    → 检索召回（先按作用域过滤，再用 BM25 关键词检索找出候选）
    → 排序与筛选（模型给每条候选打相关分，低于阈值的丢弃；再按 Generative Agents 的做法，
      把相关性、时间近因性、重要性各自归一到 0～1 后相加排序，取 Top-K）
"""
from dataclasses import dataclass

from .lang import EN
from .store import Memory, parse_time
from .manager import line

REWRITE_PROMPT = """把用户这句话改写成用于检索记忆的关键词：保留关键的人、物、事，并补上记忆里可能用到的同义说法（例如“装依赖”可以补“安装依赖 包管理器”）。用空格分隔，不超过 10 个词，只输出关键词。

{text}"""

RERANK_PROMPT = """用户问：{question}
下面是从记忆库里检索到的候选记忆。请判断每条记忆对回答这个问题有没有帮助，给出 0 到 1 的分数（1 表示直接相关，0 表示无关）。

{items}

只输出 JSON：{"scores": {"编号": 分数}}"""

REWRITE_PROMPT_EN = """Rewrite the user's message into keywords for searching memory: keep the key people, things, and events, and add synonyms that the memories might use (for example, for "install deps" also add "install dependencies package manager"). Separate them with spaces, use no more than 10 words, and output only the keywords.

{text}"""

RERANK_PROMPT_EN = """The user asks: {question}
Below are candidate memories retrieved from the memory store. For each one, judge whether it helps answer this question, and give a score from 0 to 1 (1 means directly relevant, 0 means irrelevant).

{items}

Output JSON only: {"scores": {"number": score}}"""
if EN:
    REWRITE_PROMPT, RERANK_PROMPT = REWRITE_PROMPT_EN, RERANK_PROMPT_EN


@dataclass
class Hit:
    memory: Memory
    relevance: float    # 0～1：模型判断的相关程度
    recency: float      # 0～1：decay ^ 距上次使用的小时数
    importance: float   # 0～1：重要性 / 10
    score: float


class Retriever:
    def __init__(self, store, llm, k=3, min_relevance=0.5, weights=(1.0, 1.0, 1.0), decay=0.995, recall_n=8):
        self.store, self.llm = store, llm
        self.k, self.min_relevance, self.weights, self.decay, self.recall_n = k, min_relevance, weights, decay, recall_n

    def build_query(self, text):
        return self.llm.chat([{"role": "user", "content": REWRITE_PROMPT.replace("{text}", text)}]).strip()

    def retrieve(self, question, user_id, project, now, query=None, touch=True):
        t = parse_time(now)
        query = query or self.build_query(question)
        scoped = self.store.in_scope(user_id, project)                                   # 1. 作用域过滤
        total = len(self.store.all(include_invalid=False))
        recalled = self.store.index.search(f"{query} {question}", self.recall_n, [m.id for m in scoped])   # 2. 召回
        by_id = {m.id: m for m in scoped}
        cands = [by_id[i] for i, _ in recalled]
        trace = {"query": query, "total": total, "in_scope": len(scoped), "recalled": len(cands), "dropped": []}
        if not cands:
            return [], trace
        prompt = RERANK_PROMPT.replace("{question}", question).replace("{items}", "\n".join(line(m) for m in cands))
        scores = {str(k).lstrip("#"): v for k, v in self.llm.json([{"role": "user", "content": prompt}]).get("scores", {}).items()}
        hits = []
        w_rel, w_rec, w_imp = self.weights
        for m in cands:
            rel = float(scores.get(str(m.id), 0) or 0)
            hours = max(0.0, (t - parse_time(m.last_accessed or m.created_at)).total_seconds() / 3600)
            rec, imp = self.decay ** hours, m.importance / 10
            h = Hit(m, rel, rec, imp, w_rel * rel + w_rec * rec + w_imp * imp)
            (hits if rel >= self.min_relevance else trace["dropped"]).append(h)      # 3. 相关性阈值
        hits.sort(key=lambda h: -h.score)                                              # 4. 排序
        hits = hits[:self.k]                                                           # 5. Top-K
        if touch:
            for h in hits:
                self.store.touch(h.memory.id, now)
        return hits, trace
