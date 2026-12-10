"""检查大模型配置：python labs/check.py（英文提示：python labs/check.py --lang en）

依次测试普通对话、JSON 输出和工具调用三项能力，实验会用到这三项。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from memlab.lang import EN, T  # noqa: E402
from memlab.llm import LLM, LLMError, load_config  # noqa: E402

cfg = load_config()
if not cfg:
    print(T("未找到模型配置。配置步骤：\n"
            "  1. 把 labs/.env.example 复制为 labs/.env\n"
            "  2. 填写 MEMLAB_LLM_BASE_URL、MEMLAB_LLM_API_KEY、MEMLAB_LLM_MODEL\n"
            "  3. 重新运行 python labs/check.py\n"
            "未配置时，实验以回放模式运行，使用仓库中录制的模型回复。",
            "No model configuration found. To configure one:\n"
            "  1. Copy labs/.env.example to labs/.env\n"
            "  2. Fill in MEMLAB_LLM_BASE_URL, MEMLAB_LLM_API_KEY, and MEMLAB_LLM_MODEL\n"
            "  3. Run python labs/check.py --lang en again\n"
            "Without a configuration, the labs run in replay mode, using the model replies recorded in the repository."))
    sys.exit(1)

llm = LLM(cfg["MEMLAB_LLM_BASE_URL"], cfg["MEMLAB_LLM_API_KEY"], cfg["MEMLAB_LLM_MODEL"], retries=1)
print(T(f"接口：{llm.base_url}\n模型：{llm.model}\n", f"Endpoint: {llm.base_url}\nModel: {llm.model}\n"))
tool = [{"type": "function", "function": {"name": "save_note", "description": T("保存一条笔记", "Save a note"),
         "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}}]
TOOL_TEST = T("工具调用", "Tool calling")
tests = [
    (T("普通对话", "Plain chat"), lambda: llm.chat([{"role": "user", "content": T("只回复：连通了", "Reply with just: connected")}])),
    (T("JSON 输出", "JSON output"), lambda: llm.json([{"role": "user", "content": T('输出 JSON：{"ok": true}', 'Output JSON: {"ok": true}')}])),
    (TOOL_TEST, lambda: llm.complete([{"role": "user", "content": T("用 save_note 工具保存一条笔记：明天开会", "Use the save_note tool to save a note: meeting tomorrow")}], tools=tool)
     ["message"].get("tool_calls", [{}])[0].get("function", {}).get("name") or T("模型没有调用工具", "the model did not call the tool")),
]
ok = True
for name, fn in tests:
    t = time.time()
    try:
        out = fn()
        good = not (name == TOOL_TEST and out != "save_note")
        ok &= good
        print(T(f"{'✓' if good else '✗'} {name}（{time.time() - t:.1f} 秒）：{str(out)[:60]}",
                f"{'✓' if good else '✗'} {name} ({time.time() - t:.1f} s): {str(out)[:60]}"))
    except LLMError as e:
        ok = False
        print(T(f"✗ {name}：{e}", f"✗ {name}: {e}"))
        break
if EN:
    print("\nAll three checks passed; the labs will run in live mode." if ok else "\nThe checks failed; fix the configuration as suggested above. If only tool calling fails, labs 1 and 4 cannot run in live mode; the other labs are unaffected.")
else:
    print("\n三项检查通过，运行实验时将使用真实模式。" if ok else "\n检查未通过，请按上面的提示修改配置。若只有工具调用一项失败，实验 1、4 无法使用真实模式，其余实验不受影响。")
