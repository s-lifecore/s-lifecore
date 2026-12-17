"""desktop-mascot のキャラクターを、README の中で歌わせる（まばたき・口パク・拍に合わせたゆれ・音符）。

アプリ（renderer.js）と同じく、立ち絵の上にまぶたと口を描き足して動かす。
目と口の位置は src/mascot/characters.json（アプリの characters.json から写したもの）。
"""

from __future__ import annotations

import base64
import io
import json
from functools import lru_cache

from common import SRC, Svg, f

DIR = SRC / "mascot"
ORDER = ["ponytail", "longhair", "bob"]
BEAT = 0.5  # 1 拍の秒数（120 BPM）
# 口の開き方（拍ごと）。3 人で少しずつずらして、合唱しているように見せる
LYRIC = [0.9, 0.3, 0.7, 0, 0.8, 0.5, 0.9, 0, 0.6, 0.9, 0.4, 0, 0.8, 0.3, 1.0, 0]


@lru_cache(maxsize=None)
def chars() -> dict:
    return json.loads((DIR / "characters.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def image(name: str, height: int) -> tuple[str, int, int, str]:
    """立ち絵を WebP にして返す（表示の 2 倍の解像度）。肌の色も返す。"""
    from PIL import Image

    im = Image.open(DIR / f"{name}.png").convert("RGBA")
    cfg = chars()[name]
    (x1, y1), (x2, y2) = cfg["eyes"]
    r, g, b, _ = im.getpixel((round((x1 + x2) / 2), round((y1 + y2) / 2)))
    skin = f"#{r:02x}{g:02x}{b:02x}"
    # 表示の 1.5 倍の解像度（高精細な画面でもにじまず、2 倍より 4 割ほど軽い）
    hh = round(height * 1.5)
    w = round(im.width * hh / im.height)
    small = im.resize((w, hh), Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, "WEBP", quality=72, method=6)
    return base64.b64encode(buf.getvalue()).decode(), im.width, im.height, skin


def width_for(height: float, gap: float) -> float:
    total = 0.0
    for n in ORDER:
        _, w, h, _ = image(n, int(height))
        total += w * height / h
    return total + gap * (len(ORDER) - 1)


def choir(svg: Svg, x: float, y: float, height: float, gap: float = 6, animate: bool = True) -> float:
    """3 人を並べて描き、右端の x を返す。y は足もと。"""
    c = svg.c
    cx = x
    for k, name in enumerate(ORDER):
        data, iw, ih, skin = image(name, int(height))
        cfg = chars()[name]
        s = height / ih
        w = iw * s
        top = y - height
        g = [f'<g class="bob{k}">']
        g.append(f'<ellipse cx="{f(cx + w / 2)}" cy="{f(y - 2)}" rx="{f(w * 0.32)}" ry="4" fill="{c.fg}" opacity="0.12"/>')
        g.append(f'<image href="data:image/webp;base64,{data}" x="{f(cx)}" y="{f(top)}" width="{f(w)}" height="{f(height)}"/>')
        # まぶた（ふだんは開いていて、ときどき下りてくる）
        rx, ry = cfg["eyeRx"] * s, cfg["eyeRy"] * s
        for i, (ex, ey) in enumerate(cfg["eyes"]):
            ex, ey = cx + ex * s, top + ey * s
            cid = f"eye-{name}-{i}"
            svg.defs.append(f'<clipPath id="{cid}"><ellipse cx="{f(ex)}" cy="{f(ey)}" rx="{f(rx + 1.5 * s)}" ry="{f(ry + 1.5 * s)}"/></clipPath>')
            g.append(f'<g clip-path="url(#{cid})"><rect class="lid lid{k}" x="{f(ex - rx - 3 * s)}" y="{f(ey - ry - 2 * s)}" '
                     f'width="{f(2 * rx + 6 * s)}" height="{f(2 * ry + 4 * s)}" fill="{skin}"/></g>')
        # 口（歌っている間だけ開く）
        mx, my = cx + cfg["mouth"][0] * s, top + cfg["mouth"][1] * s
        u = cfg["eyeRx"] / 15 * s * 1.4
        g.append(f'<ellipse class="mouth m{k}" cx="{f(mx)}" cy="{f(my + 1.6 * u)}" rx="{f(3.4 * u)}" ry="{f(4 * u)}" '
                 f'fill="#a8455b" stroke="#5b2a33" stroke-width="{f(0.9 * u)}"/>')
        g.append("</g>")
        svg.add("".join(g))
        if animate:
            steps = len(LYRIC)
            frames = []
            for b in range(steps):
                v = LYRIC[(b + k * 3) % steps]
                p0 = b / steps * 100
                frames.append(f"{f(p0)}% {{ transform: scaleY({f(max(v, 0.001))}); opacity: {1 if v else 0}; }}")
            frames.append(f"100% {{ transform: scaleY({f(max(LYRIC[(k * 3) % steps], 0.001))}); }}")
            svg.css.append(
                f"@keyframes sing{k} {{ {' '.join(frames)} }}"
                f" .m{k} {{ transform-box: fill-box; transform-origin: center top; opacity: 0;"
                f" animation: sing{k} {f(BEAT * steps)}s steps(1) {f(1.2 + k * 0.08)}s infinite; }}"
                f" .bob{k} {{ animation: bob {f(BEAT * 2)}s ease-in-out {f(k * BEAT / 2)}s infinite; }}"
                f" .lid{k} {{ animation: blink {f(4.2 + k * 1.3)}s ease-in-out {f(0.6 + k * 0.9)}s infinite; }}"
            )
        cx += w + gap
    if animate:
        svg.css.append(
            "@keyframes bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-3px); } }"
            "@keyframes blink { 0%, 93%, 100% { transform: scaleY(0); } 96% { transform: scaleY(1); } }"
            " .lid { transform-box: fill-box; transform-origin: center top; transform: scaleY(0); }"
            "@media (prefers-reduced-motion: reduce) { .mouth { opacity: 0; } }"
        )
    return cx - gap


NOTE = "M0 0v-11l8-2v11"  # 八分音符の棒と旗


def notes(svg: Svg, x0: float, x1: float, y: float, count: int = 5) -> None:
    """歌っている頭の上に、音符がふわっと浮かんで消える。"""
    c = svg.c
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count
        cls = f"note{i}"
        svg.add(f'<g transform="translate({f(x)} {f(y)})"><g class="{cls}" fill="{c.accent}" stroke="{c.accent}">'
                f'<path d="{NOTE}" fill="none" stroke-width="1.6" stroke-linejoin="round"/>'
                f'<ellipse cx="-2" cy="0" rx="3" ry="2.3" stroke="none"/><ellipse cx="6" cy="-2" rx="3" ry="2.3" stroke="none"/></g></g>')
        svg.css.append(
            f"@keyframes {cls} {{ 0% {{ transform: translate(0, 8px) scale(0.6); opacity: 0; }} 25% {{ opacity: 1; }}"
            f" 100% {{ transform: translate({(-1) ** i * 10}px, -26px) scale(1); opacity: 0; }} }}"
            f" .{cls} {{ opacity: 0; transform-box: fill-box; animation: {cls} 3.2s ease-out {f(1.4 + i * 0.64)}s infinite; }}"
        )
