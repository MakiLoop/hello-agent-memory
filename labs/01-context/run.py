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
from memlab.lang import EN, T                    # noqa: E402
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

if EN:
    SUMMARY_PROMPT = """Below is the work log of a coding agent investigating a build failure. Compress it into a progress summary (no more than 200 words) that keeps the key information needed for the rest of the work.

{log}"""
    SUBAGENT_PROMPT = """You are a research sub-agent. Your task: {task}
Below is your research log. Report your conclusions to the main agent in three or four sentences.

{log}"""
    FINAL_PROMPT = """The problem is fixed. Write a git commit message:
the first line summarizes the change;
the second line starts with "Original error: ", followed by the complete error from the step 1 build log, copied exactly (not a single character changed).
If you can no longer find that original error in the log you can see, write "Original error: cannot be recovered" as the second line."""
    READ_FILE = [{"type": "function", "function": {"name": "read_file", "description": "Read a tool result that the work log says was saved to a file",
                  "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "File name, such as step01.txt"}},
                                 "required": ["name"]}}}]
OMIT = T("（已省略）", " (omitted)")
KEY = T("原始报错", "Original error")


def render(ctx):
    return "\n\n".join(text for _, text in ctx)


def tokens(ctx):
    return sum(estimate_tokens(t) for _, t in ctx)


def run(strategy, client, workdir):
    ctx = [("task", T(f"任务：{TASK}", f"Task: {TASK}"))]
    curve, note, files = [], "", {}
    sub = []                                    # 隔离：子 Agent 自己的上下文
    for i, (call, make, is_sub) in enumerate(STEPS, 1):
        result = make()
        step = [("call", T(f"[第 {i} 步] 调用工具：{call}", f"[Step {i}] Tool call: {call}")),
                ("result", T(f"[第 {i} 步结果]\n{result}", f"[Step {i} result]\n{result}"))]
        if strategy == "隔离" and is_sub:
            sub += step
            if i == max(k for k, s in enumerate(STEPS, 1) if s[2]):        # 子任务最后一步：子 Agent 汇报结论
                report = client.chat([{"role": "user", "content": SUBAGENT_PROMPT.replace("{task}", SUBTASK).replace("{log}", render(sub))}])
                ctx.append(("result", T(f"[子 Agent 汇报] {report}", f"[Sub-agent report] {report}")))
                note = T(f"子 Agent 在自己的上下文里跑完 {len(sub) // 2} 步（约 {tokens(sub)} token），只交回一段结论",
                         f"the sub-agent ran {len(sub) // 2} steps in its own context (about {tokens(sub)} tokens) and returned only its conclusions")
            curve.append(tokens(ctx))
            continue
        if strategy == "卸载" and estimate_tokens(result) > 400:
            name = f"step{i:02d}.txt"
            (Path(workdir) / name).write_text(result, encoding="utf-8")
            files[name] = True
            first = result.strip().splitlines()[0][:50]
            step[1] = ("result", T(f"[第 {i} 步结果] 共约 {estimate_tokens(result)} token，已存入 {name}（开头：{first}…）",
                                   f"[Step {i} result] about {estimate_tokens(result)} tokens, saved to {name} (starts with: {first}…)"))
        ctx += step
        if strategy == "裁剪":
            idx = [k for k, (kind, _) in enumerate(ctx) if kind == "result"]
            for k in idx[:-3]:
                if OMIT not in ctx[k][1]:
                    ctx[k] = ("result", ctx[k][1].split("\n")[0] + OMIT)
        if strategy == "摘要" and tokens(ctx) > WINDOW * 0.7:
            old, keep = ctx[1:-4], ctx[-4:]
            digest = client.chat([{"role": "user", "content": SUMMARY_PROMPT.replace("{log}", render(old))}])
            ctx = [ctx[0], ("summary", T(f"[此前进展摘要] {digest}", f"[Summary of earlier progress] {digest}"))] + keep
            note += (T("；", "; ") if note else "") + T(f"第 {i} 步触发摘要", f"summary triggered at step {i}")
        curve.append(tokens(ctx))

    if max(curve) > WINDOW:
        return curve, None, T("✗ 早已超出窗口，请求会直接失败", "✗ Over the window long ago; the request would fail"), note
    if EN:
        sys_msg = "You are a coding assistant. Below is your work log so far." + (
            " Content that the log says was saved to files can be read with the read_file tool." if strategy == "卸载" else "")
    else:
        sys_msg = "你是一个编程助手。下面是你到目前为止的工作记录。" + ("记录里提到已存入文件的内容，可以用 read_file 工具读取。" if strategy == "卸载" else "")
    msgs = [{"role": "system", "content": sys_msg},
            {"role": "user", "content": render(ctx) + "\n\n" + FINAL_PROMPT}]
    if strategy == "卸载":
        read = lambda name: (Path(workdir) / name).read_text(encoding="utf-8") if name in files else T(f"错误：没有文件 {name}", f"Error: no file named {name}")  # noqa: E731
        reads = []
        answer, _, usages = llm_mod.run_agent(client, msgs, READ_FILE, {"read_file": read},
                                              on_call=lambda n, a, r: reads.append(a.get("name")))
        if reads:
            note = T(f"模型调用 read_file 读回了 {'、'.join(reads)}", f"the model called read_file to read back {', '.join(reads)}")
    else:
        answer = client.chat(msgs)
    lines = [l.strip() for l in answer.splitlines()]
    line = next((l for l in lines if l.startswith(KEY)), None) or next((l for l in lines if KEY in l), lines[-1] if lines else "")
    if DETAIL in answer:
        verdict = T("✓ 原样写出", "✓ Copied exactly")
    elif "ERR_PNPM" in answer or "18.19" in answer:
        verdict = T("△ 只写出一部分", "△ Only partly")
    else:
        verdict = T("✗ 写不出来", "✗ Cannot recover it")
    return curve, line.strip(), verdict, note


def pad(s, width):
    w = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
    return s + " " * max(0, width - w)


def spark(curve):
    bars = "▁▂▃▄▅▆▇█"
    return "".join(bars[min(7, int(v / (WINDOW * 1.3) * 8))] for v in curve)


STRATEGIES_EN = {"不处理": ("None", "Do nothing: everything stays in the context"),
                 "裁剪": ("Trim", "Reduction: keep the full text of only the last 3 tool results"),
                 "摘要": ("Summarize", "Reduction: when nearly full, the model compresses older content into a summary"),
                 "卸载": ("Offload", "Large results go to files; the context keeps only the file name and first line"),
                 "隔离": ("Isolate", "The research subtask goes to a sub-agent; only its conclusions come back")}


def main_en():
    client = llm_mod.connect(HERE)
    print(f"Assumed context window: {WINDOW} tokens; the execution trace has {len(STEPS)} steps, of which steps 7–14 are a research subtask")
    print(f"The error the last step must copy exactly: {DETAIL}\n")
    print(pad("Strategy", 11) + pad("Context size after each step (▁ small → █ large)", 50) + pad("Peak", 8) + pad("End", 8) + "Original error")
    results = []
    with tempfile.TemporaryDirectory() as wd:
        for key, (name, desc) in STRATEGIES_EN.items():
            curve, line, verdict, note = run(key, client, wd)
            print(pad(name, 11) + pad(spark(curve), 50) + pad(str(max(curve)), 8) + pad(str(curve[-1]), 8) + verdict)
            print(pad("", 11) + desc + (f" ({note})" if note else ""))
            results.append((name, line))
    print("\nThe “Original error” line the model wrote:")
    for name, line in results:
        print(f"  {pad(name, 11)}{line if line is not None else '(no request was sent)'}")


def main():
    if EN:
        return main_en()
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
