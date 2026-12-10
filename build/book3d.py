"""用透视投影把封面画成一本立着、略向左转的书（README 头图用）。只依赖 Pillow。

render(cover, out_size) -> RGBA 图：封面正面 + 左侧书脊 + 落地阴影。
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

FONTS = Path(__file__).resolve().parent / "fonts"

def _solve(a, b):
    """高斯消元解 8 元一次方程组"""
    n = len(b); m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c])); m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c] / m[c][c]; m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]

def _coeffs(dst, src):
    """PIL 的 PERSPECTIVE 参数：把输出平面上的点 dst[i] 映射回贴图上的 src[i]"""
    a, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return _solve(a, b)

def _warp(tex, quad, size):
    w, h = tex.size
    return tex.transform(size, Image.PERSPECTIVE, _coeffs(quad, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)

def _hgrad(w, h, stops):
    """水平方向的亮度系数图（L 模式，255 = 不变），stops = [(位置 0-1, 系数), ...]"""
    row = Image.new("L", (w, 1))
    px = row.load()
    for x in range(w):
        t = x / max(1, w - 1)
        for (t0, v0), (t1, v1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                v = v0 + (v1 - v0) * (t - t0) / max(1e-9, t1 - t0); break
        px[x, 0] = max(0, min(255, round(v * 255)))
    return row.resize((w, h))

def _shade(img, stops, lift=None):
    """乘上明暗；lift 是叠加的高光（同样的 stops 格式，0 = 无）"""
    rgb, a = img.convert("RGB"), img.getchannel("A") if img.mode == "RGBA" else None
    m = _hgrad(*img.size, stops).convert("RGB")
    out = ImageChops.multiply(rgb, m)
    if lift:
        out = ImageChops.add(out, _hgrad(*img.size, lift).convert("RGB"))
    out = out.convert("RGBA")
    if a: out.putalpha(a)
    return out

def _spine_rotated(w, h, title, author, base):
    """英文书脊：书名和作者横排成一行，再顺时针转 90°，竖着读时从上往下（英文书的习惯）"""
    strip = Image.new("RGBA", (h, w), base + (255,))
    d = ImageDraw.Draw(strip)
    f1 = ImageFont.truetype(str(FONTS / "NotoSerif-Bold.ttf"), int(w * .40))
    f2 = ImageFont.truetype(str(FONTS / "NotoSans-Medium.ttf"), int(w * .32))
    bb = d.textbbox((0, 0), title, font=f1)
    d.text((int(h * .085) - bb[0], (w - (bb[3] - bb[1])) / 2 - bb[1]), title, font=f1, fill=(233, 242, 240, 255))
    bb = d.textbbox((0, 0), author, font=f2)
    d.text((int(h * .93) - (bb[2] - bb[0]) - bb[0], (w - (bb[3] - bb[1])) / 2 - bb[1]), author, font=f2, fill=(156, 193, 192, 255))
    return strip.rotate(-90, expand=True)


def _spine(w, h, title, author, base=(22, 63, 68), rotate=False):
    if rotate:
        sp = _spine_rotated(w, h, title, author, base)
        return _shade(sp, [(0, .62), (.55, .92), (.86, 1.0), (1, .80)], [(0, 0), (.80, 0), (.90, .07), (1, 0)])
    sp = Image.new("RGBA", (w, h), base + (255,))
    d = ImageDraw.Draw(sp)
    f1 = ImageFont.truetype(str(FONTS / "NotoSerifSC-Bold.ttf"), int(w * .52))
    f2 = ImageFont.truetype(str(FONTS / "NotoSansSC-Medium.ttf"), int(w * .36))
    y = int(h * .085)
    for ch in title:
        if ch == " ": y += int(w * .25); continue
        bb = d.textbbox((0, 0), ch, font=f1); cw, chh = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((w - cw) / 2 - bb[0], y - bb[1]), ch, font=f1, fill=(233, 242, 240, 255)); y += max(chh, int(w * .5)) + int(w * .12)
    y = int(h * .93)
    for ch in reversed(author):
        bb = d.textbbox((0, 0), ch, font=f2); cw, chh = bb[2] - bb[0], bb[3] - bb[1]
        y -= chh + int(w * .1); d.text(((w - cw) / 2 - bb[0], y - bb[1]), ch, font=f2, fill=(156, 193, 192, 255))
    # 书脊：朝后的一侧更暗，靠近封面的折边有一道细高光
    return _shade(sp, [(0, .62), (.55, .92), (.86, 1.0), (1, .80)], [(0, 0), (.80, 0), (.90, .07), (1, 0)])

def render(cover_path, out_w, out_h, theta=33, thick=.092, shadow=.30, rim=0, spine_base=(22, 63, 68), ground=(0, 0, 0),
           title="AI 如何拥有记忆", rotate=False):
    """cover_path：封面贴图；out_w/out_h：输出画布像素；theta：向左转的角度；thick：书厚 / 书宽"""
    S = 2                                     # 内部再放大 2 倍画，最后缩小抗锯齿
    W, H = out_w * S, out_h * S
    bw = W * .62; bh = bw * 297 / 210         # 书的宽高（A4 比例）
    if bh > H * .84: bh = H * .84; bw = bh * 210 / 297
    t = bw * thick; th = math.radians(theta); D = bw * 4.2
    cx, cy = W * .54, H * .46
    def P(x, y, z):                           # 绕竖直轴转 θ（左边转向观众），再透视投影
        xr = x * math.cos(th) + z * math.sin(th); zr = -x * math.sin(th) + z * math.cos(th)
        k = D / (D - zr); return (cx + xr * k, cy + y * k)
    L, R, T, B = -bw / 2, bw / 2, -bh / 2, bh / 2
    front_q = [P(L, T, 0), P(R, T, 0), P(R, B, 0), P(L, B, 0)]
    spine_q = [P(L, T, -t), P(L, T, 0), P(L, B, 0), P(L, B, -t)]

    tex = Image.open(cover_path).convert("RGB")
    tw = int(bw * 1.15); tex = tex.resize((tw, int(tw * tex.height / tex.width)), Image.LANCZOS).convert("RGBA")
    # 封面：靠书脊的压痕（暗—亮—暗），整体左亮右略暗，再带一道很淡的斜向反光
    tex = _shade(tex, [(0, .80), (.018, .93), (.03, 1.0), (.045, .95), (.08, 1.0), (.75, .99), (1, .93)],
                 [(0, 0), (.026, .05), (.04, 0), (1, 0)])
    spine = _spine(int(t * 1.6), int(bh * 1.15), title, "Maki", spine_base, rotate)
    if rim:                                   # 深色背景下给书脊外缘一道细亮边，免得和背景糊在一起
        dr = ImageDraw.Draw(spine); dr.line([(0, 0), (0, spine.height)], fill=(150, 190, 190, int(255 * rim)), width=max(2, spine.width // 18))

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 落地阴影：书底下一条压扁的柔和椭圆，略偏右
    sh = Image.new("L", (W, H), 0); dsh = ImageDraw.Draw(sh)
    bl, br = front_q[3], front_q[2]
    x0, x1 = spine_q[3][0] - bw * .02, br[0] + bw * .18; yb = max(bl[1], br[1])
    dsh.ellipse([x0, yb - bh * .035, x1, yb + bh * .035], fill=int(255 * shadow))
    sh = sh.filter(ImageFilter.GaussianBlur(bw * .045))
    canvas.alpha_composite(Image.merge("RGBA", tuple(Image.new("L", (W, H), c) for c in ground) + (sh,)))
    canvas.alpha_composite(_warp(spine, spine_q, (W, H)))
    canvas.alpha_composite(_warp(tex, front_q, (W, H)))
    return canvas.resize((out_w, out_h), Image.LANCZOS)

if __name__ == "__main__":
    import sys
    render(sys.argv[1], 760, 940).save(sys.argv[2])
