"""检查大模型配置：python labs/check.py

依次测试普通对话、JSON 输出和工具调用三项能力，实验会用到这三项。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from memlab.llm import LLM, LLMError, load_config  # noqa: E402

cfg = load_config()
if not cfg:
    print("未找到模型配置。配置步骤：\n"
          "  1. 把 labs/.env.example 复制为 labs/.env\n"
          "  2. 填写 MEMLAB_LLM_BASE_URL、MEMLAB_LLM_API_KEY、MEMLAB_LLM_MODEL\n"
          "  3. 重新运行 python labs/check.py\n"
          "未配置时，实验以回放模式运行，使用仓库中录制的模型回复。")
    sys.exit(1)

llm = LLM(cfg["MEMLAB_LLM_BASE_URL"], cfg["MEMLAB_LLM_API_KEY"], cfg["MEMLAB_LLM_MODEL"], retries=1)
print(f"接口：{llm.base_url}\n模型：{llm.model}\n")
tool = [{"type": "function", "function": {"name": "save_note", "description": "保存一条笔记",
         "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}}]
tests = [
    ("普通对话", lambda: llm.chat([{"role": "user", "content": "只回复：连通了"}])),
    ("JSON 输出", lambda: llm.json([{"role": "user", "content": '输出 JSON：{"ok": true}'}])),
    ("工具调用", lambda: llm.complete([{"role": "user", "content": "用 save_note 工具保存一条笔记：明天开会"}], tools=tool)
     ["message"].get("tool_calls", [{}])[0].get("function", {}).get("name") or "模型没有调用工具"),
]
ok = True
for name, fn in tests:
    t = time.time()
    try:
        out = fn()
        good = not (name == "工具调用" and out != "save_note")
        ok &= good
        print(f"{'✓' if good else '✗'} {name}（{time.time() - t:.1f} 秒）：{str(out)[:60]}")
    except LLMError as e:
        ok = False
        print(f"✗ {name}：{e}")
        break
print("\n三项检查通过，运行实验时将使用真实模式。" if ok else "\n检查未通过，请按上面的提示修改配置。若只有工具调用一项失败，实验 1、4 无法使用真实模式，其余实验不受影响。")
