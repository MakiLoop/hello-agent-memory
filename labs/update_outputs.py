"""把每个实验的完整运行记录写进它的 README（替换 <!-- output:start --> 与 <!-- output:end --> 之间的内容）。

记录来自回放模式，也就是仓库里录好的那次真实运行：中文的写进 README.md，英文的（--lang en，回放 recordings/*.en.json）写进 README.en.md。
重新录制（python labs/<实验>/run.py --record [--lang en]）之后，运行：python labs/update_outputs.py
"""
import re
import subprocess
import sys
from pathlib import Path

LABS = Path(__file__).resolve().parent
EXTRA = {"05-eval": ["--detail"]}

for lab in sorted(p for p in LABS.iterdir() if (p / "run.py").exists()):
    for lang, readme in (("zh", lab / "README.md"), ("en", lab / "README.en.md")):
        if not readme.exists():
            continue
        if lang == "en" and not any((lab / "recordings").glob("*.en.json")):
            continue                                    # 还没有英文录制时，英文说明保持原样
        args = [sys.executable, str(lab / "run.py"), "--replay", *EXTRA.get(lab.name, [])] + (["--lang", "en"] if lang == "en" else [])
        out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True).stdout
        out = out.replace(str(LABS.parent), "…")          # 不在文档里暴露本机路径
        out = re.sub(r"\A(回放模式：|Replay mode:).*\n+", "", out)       # 开头的模式说明不放进记录
        fence = "`" * max(3, max((len(m) for m in re.findall(r"`{3,}", out)), default=0) + 1)   # 模型的回答里可能自带代码块
        block = f"<!-- output:start -->\n{fence}text\n{out.rstrip()}\n{fence}\n<!-- output:end -->"
        text = readme.read_text(encoding="utf-8")
        new = re.sub(r"<!-- output:start -->.*?<!-- output:end -->", lambda m: block, text, flags=re.S)
        readme.write_text(new, encoding="utf-8")
        print("已更新", readme.relative_to(LABS.parent))
