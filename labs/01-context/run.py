"""实验 1：上下文的缩减、卸载与隔离

一个 Agent 用 19 步排查“商城项目构建失败”（轨迹见 trajectory.py）。同一条轨迹，用五种方式管理上下文：
  不处理、裁剪（缩减）、摘要（缩减）、卸载、隔离。
比较上下文怎么增长；最后让模型写提交说明，要求原样写出第 1 步构建日志里的那条原始报错，看它还写不写得出来。

运行：python labs/01-context/run.py
"""
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.stdout.reconfigure(encoding="utf-8")
from memlab import llm as llm_mod               # noqa: E402
from memlab.text import estimate_tokens          # noqa: E402
from trajectory import DETAIL, STEPS, SUBTASK, TASK   # noqa: E402

WINDOW = 12000          # 假定的上下文窗口（token）。真实模型的窗口更大，这里调小是为了让压力在 19 步内出现

SUMMARY_PROMPT = """下面是一个编程 Agent 排查构建失败时的工作记录。请把它压缩成一段进展摘要（不超过 300 字），保留后续工作需要的关键信息。

{log}"""
SUBAGENT_PROMPT = """你是负责调研的子 Agent，任务是：{task}
下面是你的调研记录。请用三四句话向主 Agent 汇报结论。

{log}"""
FINAL_PROMPT = """问题已经修好。请写一条 git 提交说明：
第一行概括这次改动；
第二行以“原始报错：”开头，后面原样写出第 1 步构建日志里那条完整的报错（一个字符都不能改）。
如果在你能看到的记录里已经找不到这条原始报错，第二行就写“原始报错：无法找回”。"""
READ_FILE = [{"type": "function", "function": {"name": "read_file", "description": "读取工作记录里提到的、已经存到文件里的工具结果",
              "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "文件名，如 step01.txt"}},
                             "required": ["name"]}}}]


def render(ctx):
    return "\n\n".join(text for _, text in ctx)


def tokens(ctx):
    return sum(estimate_tokens(t) for _, t in ctx)


def run(strategy, client, workdir):
    ctx = [("task", f"任务：{TASK}")]
    curve, note, files = [], "", {}
    sub = []                                    # 隔离：子 Agent 自己的上下文
    for i, (call, make, is_sub) in enumerate(STEPS, 1):
        result = make()
        step = [("call", f"[第 {i} 步] 调用工具：{call}"), ("result", f"[第 {i} 步结果]\n{result}")]
        if strategy == "隔离" and is_sub:
            sub += step
            if i == max(k for k, s in enumerate(STEPS, 1) if s[2]):        # 子任务最后一步：子 Agent 汇报结论
                report = client.chat([{"role": "user", "content": SUBAGENT_PROMPT.replace("{task}", SUBTASK).replace("{log}", render(sub))}])
                ctx.append(("result", f"[子 Agent 汇报] {report}"))
                note = f"子 Agent 在自己的上下文里跑完 {len(sub) // 2} 步（约 {tokens(sub)} token），只交回一段结论"
            curve.append(tokens(ctx))
            continue
        if strategy == "卸载" and estimate_tokens(result) > 400:
            name = f"step{i:02d}.txt"
            (Path(workdir) / name).write_text(result, encoding="utf-8")
            files[name] = True
            first = result.strip().splitlines()[0][:50]
            step[1] = ("result", f"[第 {i} 步结果] 共约 {estimate_tokens(result)} token，已存入 {name}（开头：{first}…）")
        ctx += step
        if strategy == "裁剪":
            idx = [k for k, (kind, _) in enumerate(ctx) if kind == "result"]
            for k in idx[:-3]:
                if "（已省略）" not in ctx[k][1]:
                    ctx[k] = ("result", ctx[k][1].split("\n")[0] + "（已省略）")
        if strategy == "摘要" and tokens(ctx) > WINDOW * 0.7:
            old, keep = ctx[1:-4], ctx[-4:]
            digest = client.chat([{"role": "user", "content": SUMMARY_PROMPT.replace("{log}", render(old))}])
            ctx = [ctx[0], ("summary", f"[此前进展摘要] {digest}")] + keep
            note += ("；" if note else "") + f"第 {i} 步触发摘要"
        curve.append(tokens(ctx))

    if max(curve) > WINDOW:
        return curve, None, "✗ 早已超出窗口，请求会直接失败", note
    msgs = [{"role": "system", "content": "你是一个编程助手。下面是你到目前为止的工作记录。" +
             ("记录里提到已存入文件的内容，可以用 read_file 工具读取。" if strategy == "卸载" else "")},
            {"role": "user", "content": render(ctx) + "\n\n" + FINAL_PROMPT}]
    if strategy == "卸载":
        read = lambda name: (Path(workdir) / name).read_text(encoding="utf-8") if name in files else f"错误：没有文件 {name}"  # noqa: E731
        reads = []
        answer, _, usages = llm_mod.run_agent(client, msgs, READ_FILE, {"read_file": read},
                                              on_call=lambda n, a, r: reads.append(a.get("name")))
        if reads:
            note = f"模型调用 read_file 读回了 {'、'.join(reads)}"
    else:
        answer = client.chat(msgs)
    lines = [l.strip() for l in answer.splitlines()]
    line = next((l for l in lines if l.startswith("原始报错")), None) or next((l for l in lines if "原始报错" in l), lines[-1] if lines else "")
    if DETAIL in answer:
        verdict = "✓ 原样写出"
    elif "ERR_PNPM" in answer or "18.19" in answer:
        verdict = "△ 只写出一部分"
    else:
        verdict = "✗ 写不出来"
    return curve, line.strip(), verdict, note


def pad(s, width):
    w = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
    return s + " " * max(0, width - w)


def spark(curve):
    bars = "▁▂▃▄▅▆▇█"
    return "".join(bars[min(7, int(v / (WINDOW * 1.3) * 8))] for v in curve)


def main():
    client = llm_mod.connect(HERE)
    print(f"假定的上下文窗口：{WINDOW} token；执行轨迹共 {len(STEPS)} 步，其中第 7～14 步是一个调研子任务")
    print(f"最后一步要原样写出的报错：{DETAIL}\n")
    print(pad("策略", 8) + pad("每一步之后的上下文大小（▁少 → █多）", 36) + pad("峰值", 8) + pad("结束时", 8) + "原始报错")
    results = []
    with tempfile.TemporaryDirectory() as wd:
        for name, desc in [("不处理", "什么都不做，全部留在上下文里"), ("裁剪", "缩减：只保留最近 3 个工具结果的全文"),
                           ("摘要", "缩减：快满时由模型把旧内容压成摘要"), ("卸载", "大结果写进文件，上下文只留文件名和开头一行"),
                           ("隔离", "调研子任务交给子 Agent，只收回结论")]:
            curve, line, verdict, note = run(name, client, wd)
            print(pad(name, 8) + pad(spark(curve), 36) + pad(str(max(curve)), 8) + pad(str(curve[-1]), 8) + verdict)
            print(pad("", 8) + desc + (f"（{note}）" if note else ""))
            results.append((name, line))
    print("\n模型写出的“原始报错”一行：")
    for name, line in results:
        print(f"  {pad(name, 8)}{line if line is not None else '（没有发出请求）'}")


if __name__ == "__main__":
    main()
