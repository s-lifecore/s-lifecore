"""地図のモチーフ：実際の等高線（terrain.json）、歩いた軌跡、ピン、季節の演出、紙の質感、光の帯。"""

from __future__ import annotations

import json
import math
import os
import random
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from common import EASE, SRC, Svg, f

JST = timezone(timedelta(hours=9))
SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
           6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}
SEASON_JA = {"winter": "冬", "spring": "春", "summer": "夏", "autumn": "秋"}


def season() -> str:
    """実行した日（日本時間）の季節。README_SEASON で上書きできる（確認用）。"""
    return os.environ.get("README_SEASON") or SEASONS[datetime.now(JST).month]


@lru_cache(maxsize=None)
def terrain() -> dict | None:
    p = SRC / "terrain.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def contour(cx, cy, r, seed, n=72):
    rnd = random.Random(seed)
    a1, a2, p1, p2 = rnd.uniform(0.06, 0.12), rnd.uniform(0.03, 0.07), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        rr = r * (1 + a1 * math.sin(3 * th + p1) + a2 * math.sin(5 * th + p2))
        pts.append((cx + rr * math.cos(th), cy + rr * 0.78 * math.sin(th)))
    return "M" + " ".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


def apple_trail(cx, cy, s, seed=7):
    """歩いて描いたりんごの軌跡（少し揺らぐ折れ線）。始点は軸の付け根。"""
    rnd = random.Random(seed)
    pts = []
    n = 46
    for i in range(n + 1):
        th = -math.pi / 2 + 2 * math.pi * i / n
        r = 1 - 0.22 * max(0, -math.sin(th)) ** 6
        x = math.cos(th) * r * (1 - 0.06 * max(0, math.sin(th)))
        y = math.sin(th) * r * 0.92
        j = 0.025 if 0 < i < n else 0
        pts.append((cx + (x + rnd.uniform(-j, j)) * s, cy + (y + rnd.uniform(-j, j)) * s))
    top = pts[0]
    stem = (top[0] + 0.05 * s, top[1] - 0.32 * s)
    leaf = [(top[0] + 0.03 * s, top[1] - 0.18 * s), (top[0] + 0.32 * s, top[1] - 0.36 * s),
            (top[0] + 0.12 * s, top[1] - 0.12 * s)]
    path = pts + [stem, top] + leaf + [top]
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in path)
    loop = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
    return d, loop, pts[len(pts) // 3]


def _terrain_paths(x, y, w, h) -> tuple[list[str], list[str]]:
    """terrain.json の線を、パネルを覆うように（はみ出しは切り抜く）拡大して描く。"""
    t = terrain()
    a = t["aspect"]
    if w / h > a:
        sw, sh = w, w / a
    else:
        sw, sh = h * a, h
    ox, oy = x + (w - sw) / 2, y + (h - sh) / 2
    thin, thick = [], []
    for line in t["lines"]:
        d = "M" + " L".join(f"{f(ox + px * sw)} {f(oy + py * sh)}" for px, py in line["pts"])
        (thick if line["index"] else thin).append(d)
    return thin, thick


def map_panel(svg: Svg, x, y, w, h, *, uid: str, animate=True, radius=12, seasonal=False, walker=False, place=None):
    """角丸の地図パネル。中身は panel の中に切り抜く。"""
    c = svg.c
    real = terrain() is not None
    svg.defs.append(
        f'<clipPath id="clip-{uid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{radius}"/></clipPath>'
        # 端に向かって線を薄くする
        f'<radialGradient id="vg-{uid}" cx="50%" cy="50%" r="70%"><stop offset="55%" stop-color="#fff"/><stop offset="100%" stop-color="#fff" stop-opacity="0.15"/></radialGradient>'
        f'<mask id="vm-{uid}" maskUnits="userSpaceOnUse" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}">'
        f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="url(#vg-{uid})"/></mask>'
        # 紙の質感
        f'<filter id="grain-{uid}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="4"/>'
        f'<feColorMatrix values="0 0 0 0 {_rgb01(c.fg)} 0 0 0 0 {_rgb01(c.fg, 1)} 0 0 0 0 {_rgb01(c.fg, 2)} 0 0 0 0.9 -0.42"/></filter>'
        # ピンのまわりの光
        f'<radialGradient id="glow-{uid}"><stop offset="0%" stop-color="{c.accent}" stop-opacity="0.35"/><stop offset="100%" stop-color="{c.accent}" stop-opacity="0"/></radialGradient>'
    )
    svg.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{radius}" fill="{c.surface}"/>')
    g = [f'<g clip-path="url(#clip-{uid})">']
    g.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" filter="url(#grain-{uid})" opacity="0.22"/>')

    # 等高線
    if real:
        thin, thick = _terrain_paths(x, y, w, h)
    else:
        thin, thick = [], []
        for cx, cy, r0, seed in [(x + w * 0.12, y + h * 0.95, h * 0.62, 3), (x + w * 0.96, y + h * 0.08, h * 0.42, 11)]:
            for i in range(6):
                (thick if i == 0 else thin).append(contour(cx, cy, r0 * (1 - i * 0.15), seed + i))
    lines = (f'<path d="{" ".join(thin)}" fill="none" stroke="{c.muted}" stroke-opacity="0.38" stroke-width="0.9"/>'
             f'<path d="{" ".join(thick)}" fill="none" stroke="{c.muted}" stroke-opacity="0.6" stroke-width="1.4"/>')
    g.append(f'<g mask="url(#vm-{uid})">{lines}</g>')
    if animate:
        # 等高線の上を光の帯が通り過ぎる
        band = max(w, h) * 0.5
        svg.defs.append(
            f'<linearGradient id="sg-{uid}" x1="0" x2="1" y1="0" y2="0.35"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="0.5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="sm-{uid}" maskUnits="userSpaceOnUse" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}">'
            f'<rect class="sweep-{uid}" x="{f(x - band)}" y="{f(y - h)}" width="{f(band)}" height="{f(h * 3)}" fill="url(#sg-{uid})"/></mask>'
        )
        hl = lines.replace(f'stroke="{c.muted}"', f'stroke="{c.accent}"')
        g.append(f'<g mask="url(#sm-{uid})">{hl}</g>')
        svg.css.append(
            f"@keyframes sweep-{uid} {{ 0% {{ transform: translateX(0); }} 45%, 100% {{ transform: translateX({f(w + band * 2)}px); }} }}"
            f" .sweep-{uid} {{ animation: sweep-{uid} 9s ease-in-out 3.2s infinite; }}"
        )
    if not real:
        # 等高線が手作りのときは、道も描いて地図らしくする
        roads = [
            (f"M{f(x - 10)} {f(y + h * 0.66)} C {f(x + w * 0.3)} {f(y + h * 0.58)}, {f(x + w * 0.6)} {f(y + h * 0.8)}, {f(x + w + 10)} {f(y + h * 0.7)}", 5),
            (f"M{f(x + w * 0.72)} {f(y - 10)} C {f(x + w * 0.68)} {f(y + h * 0.4)}, {f(x + w * 0.8)} {f(y + h * 0.7)}, {f(x + w * 0.76)} {f(y + h + 10)}", 4),
        ]
        for d, sw in roads:
            g.append(f'<path d="{d}" fill="none" stroke="{c.muted}" stroke-opacity="0.45" stroke-width="{sw + 2}" stroke-linecap="round"/>')
            g.append(f'<path d="{d}" fill="none" stroke="{c.surface}" stroke-width="{sw}" stroke-linecap="round"/>')

    # 歩いた軌跡（りんご）
    s = min(w, h) * 0.3
    acx, acy = x + w * 0.46, y + h * 0.54
    d, loop, here = apple_trail(acx, acy, s)
    cls = f' class="trail-{uid}"' if animate else ""
    g.append(f'<path d="{d}" pathLength="1" fill="none" stroke="{c.accent}" stroke-width="3" stroke-linecap="round" '
             f'stroke-linejoin="round" stroke-dasharray="1 0"{cls}/>')
    sx, sy = acx, acy - 0.92 * s
    g.append(f'<circle cx="{f(sx)}" cy="{f(sy)}" r="4" fill="{c.surface}" stroke="{c.accent}" stroke-width="2"/>')
    if walker:
        # 軌跡の上を歩き続ける人（SMIL。視差効果を減らす設定では CSS で隠す）
        begin = "3.6s" if animate else "0s"
        g.append(f'<g class="walker"><circle r="5.5" fill="{c.fg}"/><circle r="2.2" fill="{c.surface}"/>'
                 f'<animateMotion dur="14s" begin="{begin}" repeatCount="indefinite" path="{loop}"/></g>')
        svg.css.append(".walker { opacity: 1; } @media (prefers-reduced-motion: reduce) { .walker { display: none; } }")
        if animate:
            svg.css.append("@keyframes walker-in { from { opacity: 0; } 99% { opacity: 0; } } .walker { animation: walker-in 3.6s both; }")
    px, py = here
    g.append(f'<circle cx="{f(px)}" cy="{f(py - 8)}" r="26" fill="url(#glow-{uid})"/>')
    if animate:
        g.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="4" fill="none" stroke="{c.accent}" stroke-width="1.5" class="ring-{uid}"/>')
    g.append(f'<g class="pin-{uid}"><path d="M{f(px)} {f(py)} c -2 -6 -8 -9 -8 -15 a 8 8 0 0 1 16 0 c 0 6 -6 9 -8 15z" '
             f'fill="{c.accent}"/><circle cx="{f(px)}" cy="{f(py - 15)}" r="3" fill="{c.surface}"/></g>')

    if seasonal:
        g.append(_season(svg, x, y, w, h, uid, animate))
    g.append("</g>")
    svg.add("".join(g))
    svg.add(f'<rect x="{f(x + 0.5)}" y="{f(y + 0.5)}" width="{f(w - 1)}" height="{f(h - 1)}" rx="{radius}" fill="none" stroke="{c.line}"/>')

    t = svg.t
    if place:
        label = f"{place} · {SEASON_JA[season()]}" if seasonal else place
        lw = _chip(svg, x + 10, y + 10, label)
        _ = lw
    if real:
        src = "地形：国土地理院" if terrain().get("source", "").startswith("国土地理院") else "地形：" + terrain().get("source", "")
        svg.text(x + w - 10, y + h - 9, src, size=t.small, color=c.muted, anchor="end")

    if animate:
        svg.css.append(
            f"@keyframes draw-{uid} {{ from {{ stroke-dasharray: 0 1; }} }}"
            f" .trail-{uid} {{ animation: draw-{uid} 2.6s ease-in-out 0.4s both; }}"
            f"@keyframes drop-{uid} {{ from {{ transform: translateY(-18px); opacity: 0; }} }}"
            f" .pin-{uid} {{ animation: drop-{uid} 0.7s {EASE} 2.8s both; }}"
            f"@keyframes ring-{uid} {{ 0% {{ transform: scale(1); opacity: 0.9; }} 70%, 100% {{ transform: scale(4.5); opacity: 0; }} }}"
            f" .ring-{uid} {{ transform-box: fill-box; transform-origin: center; opacity: 0;"
            f" animation: ring-{uid} 2.4s ease-out 3.4s infinite; }}"
        )


def _chip(svg: Svg, x, y, label) -> float:
    from common import text_w

    c, t = svg.c, svg.t
    size = t.small
    w = text_w(label, size, bold=True) + 18
    h = size * 1.75
    svg.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(h / 2)}" fill="{c.surface}" fill-opacity="0.92" stroke="{c.line}"/>')
    svg.text(x + 9, y + h * 0.7, label, size=size, weight="700", color=c.fg)
    return w


def _rgb01(hex_: str, k: int = 0) -> str:
    return f(int(hex_[1 + 2 * k:3 + 2 * k], 16) / 255)


def _season(svg: Svg, x, y, w, h, uid, animate) -> str:
    """季節の演出。冬は雪、春は桜の花びら、夏はほたる、秋は落ち葉。"""
    c = svg.c
    sea = season()
    rnd = random.Random(sea + uid)
    dark = c.name == "dark"
    n = max(10, int(w * h / 2600))
    out = []
    css = []
    for i in range(n):
        px, py = x + rnd.uniform(0, w), y + rnd.uniform(0, h)
        dur, delay = rnd.uniform(7, 13), -rnd.uniform(0, 13)
        drift = rnd.uniform(-24, 24)
        if sea == "winter":
            r = rnd.uniform(1.2, 2.6)
            shape = f'<circle cx="0" cy="0" r="{f(r)}" fill="{"#e8eef5" if dark else "#9fb3c8"}" opacity="{f(rnd.uniform(0.55, 0.95))}"/>'
            move = f"translate({f(drift)}px, {f(h + 20)}px)"
        elif sea == "spring":
            shape = (f'<path d="M0 -3.2 C 2.6 -2.4 2.6 2 0 3.2 C -2.6 2 -2.6 -2.4 0 -3.2z" transform="rotate({rnd.randint(0, 180)})" '
                     f'fill="{"#f3b6c7" if dark else "#ee9fb5"}" opacity="0.9"/>')
            move = f"translate({f(drift * 1.6)}px, {f(h + 20)}px) rotate(260deg)"
        elif sea == "autumn":
            col = rnd.choice(["#d9822b", "#c8553d", "#e0a43a"])
            shape = (f'<path d="M0 -4 C 3 -2 3 2 0 4 C -3 2 -3 -2 0 -4z M0 -4 L0 4" transform="rotate({rnd.randint(0, 180)})" '
                     f'fill="{col}" stroke="{col}" stroke-width="0.6" opacity="0.9"/>')
            move = f"translate({f(drift * 1.4)}px, {f(h + 20)}px) rotate(320deg)"
        else:  # summer：ほたる（その場で明滅しながら漂う）
            shape = f'<circle r="2" fill="#d6f06a"/><circle r="6" fill="#d6f06a" opacity="0.25"/>'
            move = f"translate({f(drift)}px, {f(rnd.uniform(-20, 20))}px)"
        if sea != "summer":
            py = y - 12 - rnd.uniform(0, h * 0.3)
        cls = f"sz-{uid}-{i}"
        out.append(f'<g transform="translate({f(px)} {f(py)})"><g class="{cls}">{shape}</g></g>')
        if animate:
            if sea == "summer":
                css.append(f"@keyframes {cls} {{ 0%, 100% {{ transform: translate(0,0); opacity: 0.2; }} 50% {{ transform: {move}; opacity: 1; }} }}"
                           f" .{cls} {{ animation: {cls} {f(dur * 0.6)}s ease-in-out {f(delay)}s infinite; }}")
            else:
                css.append(f"@keyframes {cls} {{ to {{ transform: {move}; }} }}"
                           f" .{cls} {{ animation: {cls} {f(dur)}s linear {f(delay)}s infinite; }}")
    if not animate:
        return ""
    svg.css.extend(css)
    # 動きを止めたときは季節の粒を隠す（止まった雪は汚れに見えるため）
    svg.css.append(f"@media (prefers-reduced-motion: reduce) {{ [class^='sz-{uid}'] {{ display: none; }} }}")
    return "".join(out)
