"""实验 3：时间感知的事实——失效而不删除，以及两条时间线

参照书中第七章（三）拆解的 Zep（Graphiti）：
- 记忆是一条条“事实边”：(主体, 关系, 客体)，每条都能追溯到产生它的那段对话；
- 每条事实带两条时间线：
    事实时间：这件事在现实中从何时成立（valid_at）、到何时不再成立（invalid_at）；
    记录时间：系统何时得知（created_at）、何时发现它过时（expired_at），用于审计“系统当时是怎么认为的”；
- 新事实与旧事实矛盾时，把旧边的 invalid_at 设为新边的 valid_at：旧事实失效，但不删除。
抽取事实、换算“上个月”这类说法、判断新旧事实是否矛盾、按事实作答，都由模型完成。

运行：python labs/03-temporal/run.py
"""
import json
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")
from memlab import llm as llm_mod   # noqa: E402
from memlab.lang import EN, T        # noqa: E402

SPEAKER = "小林"
EPISODES = [
    {"id": "对话 1", "at": "2026-09-01", "text": "我在 A 公司做前端。"},
    {"id": "对话 2", "at": "2026-11-20", "text": "跟你说一下，我上个月已经跳槽到 B 公司了。"},
    {"id": "对话 3", "at": "2026-12-01", "text": "B 公司的商城项目用 pnpm 装依赖。"},
    {"id": "对话 4", "at": "2026-12-03", "text": "从今天起商城项目改用 bun 了。"},
]
QUESTIONS = [   # (问题, 按哪一天取事实, 正确答案里应有的词)
    ("小林现在在哪工作？", "2026-12-09", "B 公司"),
    ("2026 年 9 月中旬，小林在哪工作？", "2026-09-15", "A 公司"),
    ("2026 年 10 月 20 日，小林在哪工作？", "2026-10-20", "B 公司"),
    ("12 月 2 日，商城项目用什么装依赖？", "2026-12-02", "pnpm"),
]

EXTRACT_PROMPT = """你在为一个 AI 助手维护一张带时间的知识图谱。说话的人是{speaker}，这句话说于 {date}。
请从中抽取事实：每条事实是（主体，关系，客体），再加上生效时间 valid_at，即这件事在现实中从哪一天开始成立。
- “我”指{speaker}；
- 按说话日期换算“上个月”“今天”“上周”等说法，精确到日；只知道月份时取当月 1 日；完全说不清就用说话日期；
- 已有的主体：{subjects}；已有的关系：{relations}。指的是同一个东西时，请沿用已有的名字。

句子：{text}

只输出 JSON：{"facts": [{"subject": "…", "relation": "…", "object": "…", "valid_at": "YYYY-MM-DD"}]}"""

INVALIDATE_PROMPT = """知识图谱里有下面这些目前仍然成立的事实：
{edges}

现在新增一条事实，从 {valid_at} 起成立：{new}
已有事实里，哪些和新事实矛盾，也就是新事实成立以后它们就不再成立？
只输出 JSON：{"invalidates": [编号, ...]}；没有就输出 {"invalidates": []}"""

TODAY = "2026-12-09"
ANSWER_PROMPT = """今天是 {today}。{intro}
{facts}

请根据这些事实回答问题；事实里没有相关信息就回答“不知道”。用一句话回答。

问题：{q}"""

if EN:
    SPEAKER = "Lin"
    EPISODES = [
        {"id": "Conversation 1", "at": "2026-09-01", "text": "I work on the frontend at Company A."},
        {"id": "Conversation 2", "at": "2026-11-20", "text": "Just so you know, I moved to Company B last month."},
        {"id": "Conversation 3", "at": "2026-12-01", "text": "Company B's shop project installs dependencies with pnpm."},
        {"id": "Conversation 4", "at": "2026-12-03", "text": "Starting today, the shop project uses bun instead."},
    ]
    QUESTIONS = [
        ("Where does Lin work now?", "2026-12-09", "Company B"),
        ("Where did Lin work in mid-September 2026?", "2026-09-15", "Company A"),
        ("Where did Lin work on October 20, 2026?", "2026-10-20", "Company B"),
        ("On December 2, what did the shop project use to install dependencies?", "2026-12-02", "pnpm"),
    ]
    EXTRACT_PROMPT = """You maintain a time-aware knowledge graph for an AI assistant. The speaker is {speaker}, and this sentence was said on {date}.
Extract facts from it: each fact is (subject, relation, object), plus valid_at, the day from which it holds in the real world.
- "I" refers to {speaker};
- Convert expressions such as "last month", "today", or "last week" relative to the date the sentence was said, down to the day; if only the month is known, use the 1st of that month; if it cannot be determined at all, use the date it was said;
- Existing subjects: {subjects}; existing relations: {relations}. When something refers to the same thing, reuse the existing name.

Sentence: {text}

Output JSON only: {"facts": [{"subject": "...", "relation": "...", "object": "...", "valid_at": "YYYY-MM-DD"}]}"""
    INVALIDATE_PROMPT = """The knowledge graph contains the following facts that currently hold:
{edges}

Now a new fact is added, holding from {valid_at}: {new}
Which of the existing facts contradict the new fact, that is, stop holding once the new fact holds?
Output JSON only: {"invalidates": [number, ...]}; if there are none, output {"invalidates": []}"""
    ANSWER_PROMPT = """Today is {today}. {intro}
{facts}

Answer the question based on these facts; if the facts contain no relevant information, answer "I don't know". Answer in one sentence.

Question: {q}"""


@dataclass
class Edge:
    id: int
    subject: str
    relation: str
    obj: str
    valid_at: str
    created_at: str
    source: str
    invalid_at: str = None
    expired_at: str = None

    def triple(self):
        return f"({self.subject}, {self.relation}, {self.obj})"

    def __str__(self):
        if EN:
            return (f"{self.triple()}  valid {self.valid_at} ~ {self.invalid_at or 'now'}"
                    f"  recorded {self.created_at}{f', found outdated {self.expired_at}' if self.expired_at else ''}  source {self.source}")
        return (f"{self.triple()}  事实时间 {self.valid_at} ~ {self.invalid_at or '至今'}"
                f"  记录于 {self.created_at}{f'，{self.expired_at} 发现过时' if self.expired_at else ''}  来源 {self.source}")


class TemporalFacts:
    def __init__(self, client):
        self.client, self.edges = client, []

    def ingest(self, ep):
        subjects = sorted({e.subject for e in self.edges}) or [T("（暂无）", "(none yet)")]
        relations = sorted({e.relation for e in self.edges}) or [T("（暂无）", "(none yet)")]
        prompt = (EXTRACT_PROMPT.replace("{speaker}", SPEAKER).replace("{date}", ep["at"]).replace("{text}", ep["text"])
                  .replace("{subjects}", T("、", ", ").join(subjects)).replace("{relations}", T("、", ", ").join(relations)))
        facts = self.client.json([{"role": "user", "content": prompt}]).get("facts", [])
        log, new_edges = [], []
        for f in facts:
            new = Edge(len(self.edges) + len(new_edges) + 1, f["subject"], f["relation"], f["object"],
                       f.get("valid_at") or ep["at"], ep["at"], ep["id"])
            live = [e for e in self.edges if e.invalid_at is None]
            if live:
                prompt = (INVALIDATE_PROMPT.replace("{edges}", "\n".join(T(f"#{e.id} {e.triple()}，{e.valid_at} 起", f"#{e.id} {e.triple()}, from {e.valid_at}") for e in live))
                          .replace("{valid_at}", new.valid_at).replace("{new}", new.triple()))
                ids = {str(i).lstrip("#") for i in self.client.json([{"role": "user", "content": prompt}]).get("invalidates", [])}
                for e in live:
                    if str(e.id) in ids and e.valid_at <= new.valid_at:
                        e.invalid_at, e.expired_at = new.valid_at, ep["at"]
                        log.append(T(f"    旧事实失效（不删除）：{e.triple()} 的失效时间设为 {new.valid_at}",
                                     f"    Old fact invalidated (not deleted): invalid_at of {e.triple()} set to {new.valid_at}"))
            new_edges.append(new)
            log.append(T(f"    新事实：{new.triple()}，从 {new.valid_at} 起成立", f"    New fact: {new.triple()}, holds from {new.valid_at}"))
        self.edges += new_edges
        return facts, log

    def as_of(self, t):
        """事实时间查询：在 t 这一天，现实中成立的是哪些事实。"""
        return [e for e in self.edges if e.valid_at <= t and (e.invalid_at is None or t < e.invalid_at)]

    def believed_at(self, t):
        """记录时间查询：在 t 这一天，系统自己认为成立的是哪些事实（只看当时已经记录、还没发现过时的）。"""
        return [e for e in self.edges if e.created_at <= t and (e.expired_at is None or t < e.expired_at) and e.valid_at <= t]


def answer(client, intro, facts, q):
    prompt = (ANSWER_PROMPT.replace("{today}", TODAY).replace("{intro}", intro)
              .replace("{facts}", "\n".join(facts) or T("（无）", "(none)")).replace("{q}", q))
    return client.chat([{"role": "user", "content": prompt}])


def dated(edges):
    return [T(f"{e.triple()}，{e.valid_at} 起成立", f"{e.triple()}, holds from {e.valid_at}") for e in edges]


def main_en():
    client = llm_mod.connect(HERE)
    tf, overwrite = TemporalFacts(client), {}
    print("━━━━ Write the four conversations in order (the model extracts facts and judges whether new and old facts conflict) ━━━━")
    for ep in EPISODES:
        print(f"\n  [{ep['at']}] {ep['id']}: {ep['text']}")
        facts, log = tf.ingest(ep)
        print("\n".join(log))
        for f in facts:                                   # control group: a common "overwrite" store, where new values replace old ones
            overwrite[(f["subject"], f["relation"])] = f["object"]

    print("\n━━━━ Questions: the model answers each question from the facts that each kind of storage finds ━━━━")
    for q, t, want in QUESTIONS:
        a = answer(client, f"Below are the facts that held on {t}:", dated(tf.as_of(t)), q)
        b = answer(client, "Below are the facts saved in the memory store (new values simply overwrite old ones):",
                   [f"({s}, {r}, {o})" for (s, r), o in overwrite.items()], q)
        print(f"\n  Q: {q}")
        ok = lambda s: "✓" if want.replace(" ", "").lower() in s.replace(" ", "").lower() else "✗"   # noqa: E731
        print(f"    Two timelines (facts that held on {t}): {a}  {ok(a)}")
        print(f"    Overwrite (only the latest values remain): {b}  {ok(b)}")

    print("\n━━━━ When the two timelines differ ━━━━")
    q = "Where did Lin work on October 20, 2026?"
    print(f"  Q: {q}")
    print(f"    By valid time (what was true in reality): {answer(client, 'Below are the facts that held on 2026-10-20:', dated(tf.as_of('2026-10-20')), q)}")
    print(f"    By record time (what the system believed then): {answer(client, 'Below are the facts the system had on record on 2026-10-20 and believed to hold at the time:', dated(tf.believed_at('2026-10-20')), q)}")
    print("    Lin changed jobs in October but did not tell the assistant until November 20. So if the assistant answered Company A on October 20,")
    print("    the system was not wrong; it simply did not know yet. The record-time timeline lets you check afterwards what the system believed at the time.")

    print("\n━━━━ All facts (invalidated ones are still here, and each traces back to its source conversation) ━━━━")
    for e in tf.edges:
        print(f"  {e}")


def main():
    if EN:
        return main_en()
    client = llm_mod.connect(HERE)
    tf, overwrite = TemporalFacts(client), {}
    print("━━━━ 依次写入四段对话（由模型抽取事实、判断新旧是否矛盾） ━━━━")
    for ep in EPISODES:
        print(f"\n  [{ep['at']}] {ep['id']}：{ep['text']}")
        facts, log = tf.ingest(ep)
        print("\n".join(log))
        for f in facts:                                   # 对照组：常见的“覆盖写”，新值直接覆盖旧值
            overwrite[(f["subject"], f["relation"])] = f["object"]

    print("\n━━━━ 提问：同一个问题，交给两种存储方式找来的事实，由模型作答 ━━━━")
    for q, t, want in QUESTIONS:
        a = answer(client, f"下面是在 {t} 这一天成立的事实：", dated(tf.as_of(t)), q)
        b = answer(client, "下面是记忆库里保存的事实（新的值会直接覆盖旧的值）：", [f"({s}, {r}, {o})" for (s, r), o in overwrite.items()], q)
        print(f"\n  问：{q}")
        ok = lambda s: "✓" if want.replace(" ", "") in s.replace(" ", "") else "✗"   # noqa: E731
        print(f"    双时间线（取 {t} 那天成立的事实）：{a}  {ok(a)}")
        print(f"    覆盖写（只剩最新的值）：          {b}  {ok(b)}")

    print("\n━━━━ 两条时间线不一样的时候 ━━━━")
    q = "2026 年 10 月 20 日那天，小林在哪工作？"
    print(f"  问：{q}")
    print(f"    按事实时间（现实中是什么）：{answer(client, '下面是在 2026-10-20 这一天成立的事实：', dated(tf.as_of('2026-10-20')), q)}")
    print(f"    按记录时间（系统当时以为是什么）：{answer(client, '下面是系统在 2026-10-20 这一天记录在案、当时认为成立的事实：', dated(tf.believed_at('2026-10-20')), q)}")
    print("    小林 10 月就换了工作，但直到 11 月 20 日才告诉助手。所以 10 月 20 日那天助手若回答 A 公司，")
    print("    并不是系统出错，而是当时还不知道。记录时间这条线就是为了事后能核对“系统当时是怎么认为的”。")

    print("\n━━━━ 全部事实（失效的也都还在，每条都能追溯到来源对话） ━━━━")
    for e in tf.edges:
        print(f"  {e}")


if __name__ == "__main__":
    main()
