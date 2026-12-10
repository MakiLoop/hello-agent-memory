"""分词、BM25 与相似度：给中英文混排的短文本用，只依赖标准库。

中文没有空格，这里把连续的汉字切成“相邻两字”（bigram），再补上单字；
英文、数字、包名（如 lodash、pnpm）按单词切。对几十到几千条记忆来说足够了。
"""
import math
import re
from collections import Counter

from .lang import EN

_WORD = re.compile(r"[a-z0-9][a-z0-9_.+\-]*")
_CJK = re.compile(r"[\u4e00-\u9fff]+")
STOPWORDS = set("的 了 是 在 我 你 他 她 它 们 和 与 及 也 就 都 而 着 吧 呢 吗 啊 呀 哈 这 那 个 一 有 要 会 能 把 被 给 让 对 从 到 为 以 之 么 什 怎 用 下 说 再 还 很 得 地 先".split())
# 英文模式：去掉虚词，再做一点最简单的词形归并（dependencies / dependency、upgraded / upgrade 能互相匹配）
EN_STOPWORDS = set("""a an the and or but nor of to in on at for with by from as into onto about over under after before
is are was were be been being am do does did done have has had having it its this that these those there here
i me my mine we us our you your he him his she her they them their what which who whom whose when where why how
all any both each few more most other some such no not only own same so than too very can could will would shall
should may might must just also again then once up down out off if s t don doesn didn won let""".split())


def _stem(w):
    for suf, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and not w.endswith("ss"):
            w = w[: -len(suf)] + keep
            break
    return w[:-1] if w.endswith("e") and len(w) > 4 else w     # upgrade / upgraded / upgrading → upgrad


def tokenize(text):
    """'升级 lodash 后构建挂了' -> ['lodash', '升级', '后构', '构建', '建挂', '升', '级', '构', '建', '挂']"""
    text = text.lower()
    if EN:
        words = (w.rstrip("._+-") for w in _WORD.findall(text))
        return [_stem(w) for w in words if w and w not in EN_STOPWORDS]
    toks = _WORD.findall(text)
    for run in _CJK.findall(text):
        toks += [a + b for a, b in zip(run, run[1:])]
        toks += [c for c in run if c not in STOPWORDS]
    return toks


def estimate_tokens(text):
    """粗略估算 token 数：一个汉字约 1 个 token，一个英文单词约 1.3 个，其余符号约 4 个字符 1 个。"""
    cjk = sum(len(r) for r in _CJK.findall(text))
    words = len(re.findall(r"[A-Za-z0-9_]+", text))
    rest = len(re.sub(r"[\u4e00-\u9fffA-Za-z0-9_\s]", "", text))
    return int(cjk + words * 1.3 + rest / 4) + 1


def jaccard(a, b):
    """两段文本的词集合重合度（0～1），用来判断是否重复。"""
    sa, sb = set(tokenize(a)), set(tokenize(b))
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


class BM25:
    """经典的 BM25 关键词检索，支持增删文档。"""

    def __init__(self, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = {}          # doc_id -> Counter(词 -> 次数)
        self.df = Counter()     # 词 -> 出现在多少篇文档里
        self.total_len = 0

    def __len__(self):
        return len(self.docs)

    def add(self, doc_id, text):
        if doc_id in self.docs:
            self.remove(doc_id)
        tf = Counter(tokenize(text))
        self.docs[doc_id] = tf
        self.df.update(tf.keys())
        self.total_len += sum(tf.values())

    def remove(self, doc_id):
        tf = self.docs.pop(doc_id, None)
        if tf:
            self.df.subtract(tf.keys())
            self.total_len -= sum(tf.values())

    def idf(self, term):
        n, df = len(self.docs), self.df.get(term, 0)
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def scores(self, query, doc_ids=None):
        q = set(tokenize(query))
        ids = self.docs.keys() if doc_ids is None else [i for i in doc_ids if i in self.docs]
        avg = self.total_len / max(1, len(self.docs))
        out = {}
        for i in ids:
            tf, dl = self.docs[i], sum(self.docs[i].values())
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf(t) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / avg))
            if s > 0:
                out[i] = s
        return out

    def coverage(self, query, doc_id):
        """查询里的词有多大比例（按 idf 加权）出现在这篇文档中，0～1。
        BM25 分数没有固定上限，不好设阈值；覆盖率是绝对量，适合用来判断“够不够相关”。"""
        q = set(tokenize(query))
        tf = self.docs.get(doc_id, {})
        total = sum(self.idf(t) for t in q)
        return sum(self.idf(t) for t in q if t in tf) / total if total else 0.0

    def search(self, query, k=10, doc_ids=None):
        s = self.scores(query, doc_ids)
        return sorted(s.items(), key=lambda x: -x[1])[:k]
