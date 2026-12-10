"""实验的语言：默认中文；命令行加 --lang en（或设环境变量 MEMLAB_LANG=en）切到英文。

英文模式下，提示词、场景数据、程序输出都换成英文，回放记录用各实验 recordings/ 下的 *.en.json。
中文的提示词和输出一个字都不改，所以中文的回放记录照常可用。
"""
import os
import sys


def _pick():
    if "--lang" in sys.argv:
        i = sys.argv.index("--lang")
        value = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
        del sys.argv[i:i + 2]          # 从命令行里拿掉，免得实验自己的参数解析报错
        return value
    return os.environ.get("MEMLAB_LANG", "zh")


LANG = "en" if _pick().lower().startswith("en") else "zh"
EN = LANG == "en"


def T(zh, en):
    """按当前语言取文字：T("中文", "English")"""
    return en if EN else zh
