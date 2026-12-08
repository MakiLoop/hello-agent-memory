"""实验 5：给记忆系统做一次小评测

用一个为教学构造的小评测集（5 次会话、12 道题，题型参照 LongMemEval 的五项能力），对比三种做法：
  全量历史：把所有对话按时间拼起来，超出预算时只保留最近的部分（相当于上下文窗口装不下）；
  朴素 RAG：把每轮对话切成一段，按关键词检索出最相关的 3 段，不设阈值；
  记忆系统：memlab，写入时由模型提炼、比对，冲突以新为准，检索时由模型打相关分并设阈值。
三种做法使用同一个改写后的查询，最后都交给同一个模型作答，再由模型对照参考答案判分。

评两件事：
  上下文是否到位：答题需要的信息是否都进了上下文、有没有夹带过时信息（按关键词判断，结果是确定的）；
  回答是否正确：模型拿着这份上下文作答，答得对不对（由模型对照参考答案判分）。

运行：python labs/05-eval/run.py            （加 --detail 看每道题的上下文、回答和判分理由）
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")
from memlab import MemorySystem, handoff, llm as llm_mod   # noqa: E402
from memlab.text import BM25, estimate_tokens              # noqa: E402

BUDGET = 600          # 全量历史的上下文预算（token），超出时丢掉最早的内容
TYPES = ["信息抽取", "多会话推理", "时间推理", "知识更新", "拒答"]
METHODS = ["全量历史", "朴素 RAG", "记忆系统", "记忆系统·整条替换"]
ANSWER_SYSTEM = ("你是用户的 AI 助手，今天是 {today}。请根据提供的资料回答用户的问题：资料能直接回答或能合理推断出答案的，就给出答案；"
                 "资料里确实没有相关信息时，回答“不知道”，不要编造。回答用一两句话。")
JUDGE_PROMPT = """请判断助手的回答是否正确。今天是 {today}，资料里的事都发生在今天之前。

问题：{q}
参考答案：{ref}
助手的回答：{ans}

判断标准：核心结论与参考答案一致就算正确，不要求字面相同；回答里多给的背景（以前的情况、发生的时间等）只要不与参考答案矛盾，不扣分；
参考答案是“不知道”时，助手必须明确表示不知道或没有相关信息才算正确；如果助手把已经过时的信息当成现在的答案，算错误。
只输出 JSON：{"correct": true 或 false, "reason": "一句话理由"}"""


def transcript(bench):
    return [f"[{s['time'][:10]}] 用户：{t['user']}\n助手：{t['assistant']}" for s in bench["sessions"] for t in s["turns"]]


def full_history(chunks):
    kept, used = [], 0
    for c in reversed(chunks):
        used += estimate_tokens(c)
        if used > BUDGET:
            break
        kept.append(c)
    return "\n".join(reversed(kept))


def build_memlab(bench, client, update="merge", extracted=None):
    """update="replace" 是对照组：更新记忆时不让模型写补充版，直接用新记忆整条替换旧的。
    两套系统共用同一份提取结果（extracted），只在“怎么更新”这一点上不同。"""
    mem = MemorySystem(client, write_mode="async", verbose=False, update=update, k=3, min_relevance=0.5)
    if extracted is not None:
        extract = mem.writer.process

        def process(text, now, project):
            if (text, now, project) not in extracted:
                extracted[(text, now, project)] = extract(text, now, project)
            return extracted[(text, now, project)]
        mem.writer.process = process
    for s in bench["sessions"]:
        for i, t in enumerate(s["turns"], 1):
            mem.observe(t["user"], bench["user_id"], None, s["time"], f"{s['id']}#{i}")
        mem.end_session(s["time"])
    mem.maintain(bench["now"])
    return mem


def judge_context(q, ctx):
    if q["type"] == "拒答":
        return (not ctx.strip(), "什么也没注入" if not ctx.strip() else "注入了无关内容，模型可能据此编造答案")
    flat = re.sub(r"\s+", "", ctx)                     # 比对前去掉空白：“AI 教育”和“AI教育”算同一个词
    missing = [g for g in q["gold"] if re.sub(r"\s+", "", g) not in flat]
    stale = [o for o in q.get("outdated", []) if re.sub(r"\s+", "", o) in flat]
    if missing:
        return False, f"缺少：{'、'.join(missing)}"
    if stale:
        return False, f"夹带过时信息：{stale[0]}"
    return True, "所需信息都在，且没有过时信息"


def pad(s, width):
    w = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
    return s + " " * max(0, width - w)


def table(title, score, total, extra=None):
    print(title + "\n")
    print(pad("", 20) + "".join(pad(t, 12) for t in TYPES) + pad("合计", 8) + (extra[0] if extra else ""))
    for m in METHODS:
        row = pad(m, 20) + "".join(pad(f"{score[m][t]}/{total[t]}", 12) for t in TYPES)
        row += pad(f"{sum(score[m].values())}/{sum(total.values())}", 8) + (extra[1][m] if extra else "")
        print(row)
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detail", action="store_true", help="打印每道题、每种做法的上下文、回答与判分理由")
    client = llm_mod.connect(HERE)
    args = ap.parse_args()
    bench = json.loads((HERE / "minibench.json").read_text(encoding="utf-8"))
    chunks = transcript(bench)
    print(f"评测集：{len(bench['sessions'])} 次会话、{len(chunks)} 轮对话、{len(bench['questions'])} 道题；"
          f"完整对话约 {estimate_tokens(chr(10).join(chunks))} token，全量历史的预算是 {BUDGET} token")
    print("正在由模型写入记忆、改写查询、作答和判分……\n")

    extracted = {}
    mem = build_memlab(bench, client, "merge", extracted)
    mem_replace = build_memlab(bench, client, "replace", extracted)
    rag = BM25()
    for i, c in enumerate(chunks):
        rag.add(i, c)

    # 1. 每道题：改写查询 → 三种做法各自组装上下文
    def contexts(q):
        query = mem.retriever.build_query(q["q"])
        found = {}
        for name, m in (("记忆系统", mem), ("记忆系统·整条替换", mem_replace)):
            hits, _ = m.retriever.retrieve(q["q"], bench["user_id"], None, bench["now"], query=query, touch=False)
            found[name] = handoff.format_block([h.memory for h in hits])
        return {"全量历史": full_history(chunks),
                "朴素 RAG": "\n".join(chunks[i] for i, _ in rag.search(f"{query} {q['q']}", k=3)), **found}
    with ThreadPoolExecutor(6) as ex:
        ctxs = list(ex.map(contexts, bench["questions"]))

    # 2. 每种做法、每道题：模型作答，再由模型判分
    def answer_and_judge(job):
        q, ctx = job
        today = bench["now"][:10]
        ans = client.chat([{"role": "system", "content": ANSWER_SYSTEM.replace("{today}", today)},
                           {"role": "user", "content": f"资料：\n{ctx or '（无）'}\n\n问题：{q['q']}"}])
        j = client.json([{"role": "user", "content": JUDGE_PROMPT.replace("{today}", today).replace("{q}", q["q"])
                          .replace("{ref}", q["answer"]).replace("{ans}", ans)}])
        return ans, bool(j.get("correct")), j.get("reason", "")
    # 不同做法拿到的上下文一模一样时，只作答、判分一次，结果共用
    pairs = [(i, ctxs[i][m]) for i in range(len(bench["questions"])) for m in METHODS]
    unique = list(dict.fromkeys(pairs))
    with ThreadPoolExecutor(6) as ex:
        results = dict(zip(unique, ex.map(answer_and_judge, [(bench["questions"][i], c) for i, c in unique])))
    graded = [results[p] for p in pairs]

    ctx_score = {m: defaultdict(int) for m in METHODS}
    ans_score = {m: defaultdict(int) for m in METHODS}
    tokens = {m: [] for m in METHODS}
    total = defaultdict(int)
    for i, q in enumerate(bench["questions"]):
        total[q["type"]] += 1
        if args.detail:
            print(f"━━ [{q['type']}] {q['q']}（参考答案：{q['answer']}）")
        for j, m in enumerate(METHODS):
            ctx = ctxs[i][m]
            ans, ok_ans, why_ans = graded[i * len(METHODS) + j]
            ok_ctx, why_ctx = judge_context(q, ctx)
            ctx_score[m][q["type"]] += ok_ctx
            ans_score[m][q["type"]] += ok_ans
            tokens[m].append(estimate_tokens(ctx) if ctx else 0)
            if args.detail:
                print(f"  {m}：上下文 {'✓' if ok_ctx else '✗'}（{why_ctx}）  回答 {'✓' if ok_ans else '✗'}：{ans}")
                if not ok_ans:
                    print(f"      判分理由：{why_ans}")
                if m != "全量历史":
                    print("      " + (ctx or "（空）").replace("\n", "\n      "))
        if args.detail:
            print()

    avg = {m: f"{sum(tokens[m]) / len(tokens[m]):.0f} token" for m in METHODS}
    table("上下文是否到位（答题需要的信息都在、且没有过时信息的题数）：", ctx_score, total, ("平均上下文", avg))
    table("回答是否正确（模型拿着这份上下文作答，由模型对照参考答案判分）：", ans_score, total)
    print("这是为了演示差别而构造的小数据集，不代表各种做法在真实场景中的排名。跑分千万条，实测第一条。")


if __name__ == "__main__":
    main()
