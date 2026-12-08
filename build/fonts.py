"""准备排版用的静态字体（build/fonts/*.ttf）。

Chromium 导出 PDF 时，只有 TrueType 轮廓的静态字体能正常嵌入；可变字体或 CFF（.otf）会变成 Type3，
PDF 里的文字就复制不出来了。所以从 Noto Sans SC / Noto Serif SC 的可变字体按需要的字重各切出一份静态 TTF。

来源（按顺序找）：Windows 自带的 C:/Windows/Fonts/Noto*SC-VF.ttf → google/fonts 仓库的可变字体（SIL OFL 1.1）。
用法：python build/fonts.py（build.py 会自动调用，已有的不重做）
"""
import sys, urllib.request
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTS = Path(__file__).resolve().parent / "fonts"
SOURCES = {
    "NotoSansSC": [Path("C:/Windows/Fonts/NotoSansSC-VF.ttf"),
                   "https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf"],
    "NotoSerifSC": [Path("C:/Windows/Fonts/NotoSerifSC-VF.ttf"),
                    "https://github.com/google/fonts/raw/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf"],
}
WANT = {"NotoSansSC": {"Regular": 400, "Medium": 500, "Bold": 700},          # 对应 theme/book.css 的 @font-face
        "NotoSerifSC": {"SemiBold": 600, "Bold": 700, "Black": 900}}

def source(family):
    for s in SOURCES[family]:
        if isinstance(s, Path):
            if s.exists(): return s
        else:
            dst = FONTS / f"{family}-VF.ttf"
            if not dst.exists():
                print(f"下载 {family} 可变字体……"); urllib.request.urlretrieve(s, dst)
            return dst
    raise SystemExit(f"找不到 {family} 的可变字体")

def ensure():
    FONTS.mkdir(exist_ok=True)
    for family, weights in WANT.items():
        todo = {n: w for n, w in weights.items() if not (FONTS / f"{family}-{n}.ttf").exists()}
        if not todo: continue
        src = source(family)
        for name, w in todo.items():
            f = instancer.instantiateVariableFont(TTFont(src), {"wght": w})
            f.save(FONTS / f"{family}-{name}.ttf"); print("生成", f"{family}-{name}.ttf")

if __name__ == "__main__":
    ensure()
