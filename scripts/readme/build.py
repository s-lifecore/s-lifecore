"""プロフィール README の図（SVG）と README.md を生成する。

    pip install budoux        # 任意。和文をことばの切れ目で折り返す
    python scripts/readme/build.py

- 内容は content.py にまとめてある。文言を直すときは content.py だけを直す。
- すべての図に「ライト・ダーク × 本文欄の幅 4 段階」の 8 枚を用意し、<picture> で 1 枚だけ出す。
- GitHub での活動の図（stats-*.svg）は stats.py が毎日作る。まだないときだけ仮の図を置く。
- SVG は手で直さず、このスクリプトを直してから書き出す。
"""

from __future__ import annotations

import base64
import math
import random
from html import escape

import content as C
from common import (
    CARD_RATIO,
    EASE,
    GUTTER,
    MONO,
    OUT,
    REL,
    ROOT,
    SRC,
    THEMES,
    TIERS,
    Svg,
    Theme,
    Tier,
    check,
    f,
    picture_set,
    text_w,
    wrap,
)

ARROW_NE = "M3 11 11 3M5 3h6v6"  # ↗（12×12、線で描く）

# ---------------------------------------------------------------------------
# 地図のモチーフ（等高線・道・歩いた軌跡・ピン）
# ---------------------------------------------------------------------------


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
        # 上にくぼみ、下は少しすぼむ
        r = 1 - 0.22 * max(0, -math.sin(th)) ** 6
        x = math.cos(th) * r * (1 - 0.06 * max(0, math.sin(th)))
        y = math.sin(th) * r * 0.92
        j = 0.025 if 0 < i < n else 0
        pts.append((cx + (x + rnd.uniform(-j, j)) * s, cy + (y + rnd.uniform(-j, j)) * s))
    top = pts[0]
    stem = [(top[0], top[1]), (top[0] + 0.05 * s, top[1] - 0.32 * s)]
    leaf = [(top[0] + 0.03 * s, top[1] - 0.18 * s), (top[0] + 0.32 * s, top[1] - 0.36 * s),
            (top[0] + 0.12 * s, top[1] - 0.12 * s)]
    path = pts + stem[1:] + [stem[0]] + leaf + [(top[0], top[1])]
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in path)
    return d, pts[len(pts) // 3]


def map_panel(svg: Svg, x, y, w, h, *, uid: str, animate=True, radius=12):
    """角丸の地図パネル。地図の中身は panel の中に切り抜く。"""
    c = svg.c
    svg.defs.append(f'<clipPath id="clip-{uid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{radius}"/></clipPath>')
    svg.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{radius}" fill="{c.surface}"/>')
    g = [f'<g clip-path="url(#clip-{uid})">']
    # 等高線
    for k, (cx, cy, r0, seed) in enumerate([(x + w * 0.12, y + h * 0.95, h * 0.62, 3), (x + w * 0.96, y + h * 0.08, h * 0.42, 11)]):
        for i in range(6):
            g.append(f'<path d="{contour(cx, cy, r0 * (1 - i * 0.15), seed + i)}" fill="none" stroke="{c.muted}" stroke-opacity="0.35" stroke-width="1"/>')
    # 道（太い道 2 本と細い道）
    roads = [
        (f"M{f(x - 10)} {f(y + h * 0.66)} C {f(x + w * 0.3)} {f(y + h * 0.58)}, {f(x + w * 0.6)} {f(y + h * 0.8)}, {f(x + w + 10)} {f(y + h * 0.7)}", 5),
        (f"M{f(x + w * 0.72)} {f(y - 10)} C {f(x + w * 0.68)} {f(y + h * 0.4)}, {f(x + w * 0.8)} {f(y + h * 0.7)}, {f(x + w * 0.76)} {f(y + h + 10)}", 4),
        (f"M{f(x + w * 0.2)} {f(y - 10)} L {f(x + w * 0.28)} {f(y + h + 10)}", 2),
        (f"M{f(x - 10)} {f(y + h * 0.28)} L {f(x + w + 10)} {f(y + h * 0.2)}", 2),
    ]
    for d, sw in roads:
        g.append(f'<path d="{d}" fill="none" stroke="{c.muted}" stroke-opacity="0.45" stroke-width="{sw + 2}" stroke-linecap="round"/>')
        g.append(f'<path d="{d}" fill="none" stroke="{c.surface}" stroke-width="{sw}" stroke-linecap="round"/>')
    # 歩いた軌跡（りんご）
    s = min(w, h) * 0.3
    acx, acy = x + w * 0.46, y + h * 0.54
    d, here = apple_trail(acx, acy, s)
    cls = f' class="trail-{uid}"' if animate else ""
    g.append(f'<path d="{d}" pathLength="1" fill="none" stroke="{c.accent}" stroke-width="3" stroke-linecap="round" '
             f'stroke-linejoin="round" stroke-dasharray="1 0"{cls}/>')
    # 現在地のピン（軸の付け根）
    sx, sy = acx, acy - 0.92 * s
    g.append(f'<circle cx="{f(sx)}" cy="{f(sy)}" r="4" fill="{c.surface}" stroke="{c.accent}" stroke-width="2"/>')
    px, py = here
    pin = (f'<g class="pin-{uid}"><path d="M{f(px)} {f(py)} c -2 -6 -8 -9 -8 -15 a 8 8 0 0 1 16 0 c 0 6 -6 9 -8 15z" '
           f'fill="{c.accent}"/><circle cx="{f(px)}" cy="{f(py - 15)}" r="3" fill="{c.surface}"/></g>')
    if animate:
        g.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="4" fill="none" stroke="{c.accent}" stroke-width="1.5" class="ring-{uid}"/>')
    g.append(pin)
    g.append("</g>")
    svg.add("".join(g))
    svg.add(f'<rect x="{f(x + 0.5)}" y="{f(y + 0.5)}" width="{f(w - 1)}" height="{f(h - 1)}" rx="{radius}" fill="none" stroke="{c.line}"/>')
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


# ---------------------------------------------------------------------------
# 図 1：冒頭
# ---------------------------------------------------------------------------


def hero(t: Tier, c: Theme) -> tuple[str, float]:
    svg = Svg(t, c)
    narrow = t.kind == "narrow"
    if narrow:
        map_h = 128 if t.name == "xs" else 150
        map_panel(svg, 0, 0, t.width, map_h, uid="hero")
        x, y, col = 0, map_h + 34, t.width
    else:
        mw = 300 if t.kind == "wide" else 214
        x, y, col = 0, 26, t.width - mw - 28
    name_size = {"xs": 34, "narrow": 40, "mid": 42, "wide": 50}[t.name]

    svg.text(x, y, f"@{C.USER}", size=t.small, color=c.accent, mono=True, cls="in in0")
    y += name_size * 1.08
    svg.text(x - 1, y, C.NAME, size=name_size, weight="800", cls="in in1", spacing="-0.5")
    y += t.base * 1.9
    sub = f"{C.NAME_JA}｜{C.AFFILIATION}"
    sub_lines = wrap(sub, t.base, col) if text_w(sub, t.base) > col else [sub]
    for line in sub_lines:
        svg.text(x, y, line, size=t.base, color=c.muted, weight="600", cls="in in2")
        y += t.base * 1.5
    y += t.base * 0.6
    lines = wrap(C.INTRO, t.base, col)
    delay = 0.7
    for i, line in enumerate(lines):
        lw = text_w(line, t.base) + 4
        cid = f"type{i}"
        svg.defs.append(f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y - t.base * 1.2)}" width="{f(lw)}" height="{f(t.base * 1.6)}" class="tw tw{i}"/></clipPath>')
        svg.add(f'<g clip-path="url(#{cid})">')
        svg.text(x, y, line, size=t.base)
        svg.add("</g>")
        dur = 0.045 * len(line)
        svg.css.append(f".tw{i} {{ animation: type {f(dur)}s steps({len(line)}) {f(delay)}s both; }}")
        delay += dur + 0.05
        if i == len(lines) - 1:
            svg.add(f'<rect x="{f(x + lw)}" y="{f(y - t.base * 0.95)}" width="2" height="{f(t.base * 1.15)}" fill="{c.accent}" class="cursor"/>')
            svg.css.append(f".cursor {{ animation: blink 1.05s steps(1) {f(delay)}s infinite; }}")
        y += t.base * 1.65
    y += t.base * 0.4
    # モットーと関心
    tx = x
    chip_h = t.small * 1.9
    items = [(f"“{C.MOTTO}”", True)] + [(s, False) for s in C.INTERESTS]
    for k, (label, strong) in enumerate(items):
        lw = text_w(label, t.small, mono=not strong, bold=strong) + 20
        if tx + lw > col and tx > x:
            tx = x
            y += chip_h + 8
        fill = c.accent_soft if strong else "none"
        stroke = c.accent_soft if strong else c.line
        svg.add(f'<g class="in in{3 + k}"><rect x="{f(tx + 0.5)}" y="{f(y - chip_h * 0.68)}" width="{f(lw)}" height="{f(chip_h)}" rx="{f(chip_h / 2)}" '
                f'fill="{fill}" stroke="{stroke}"/>')
        svg.text(tx + 10.5, y + t.small * 0.06, label, size=t.small, color=c.accent if strong else c.muted,
                 weight="700" if strong else None, mono=not strong)
        svg.add("</g>")
        tx += lw + 8
    height = y + chip_h * 0.32 + 4
    if not narrow:
        mh = max(height, 196)
        height = mh
        map_panel(svg, t.width - mw, 0, mw, mh, uid="hero")
    svg.css.append(
        "@keyframes type { from { transform: scaleX(0); } }"
        " .tw { transform-box: fill-box; transform-origin: left; }"
        "@keyframes blink { 50% { opacity: 0; } }"
        f"@keyframes rise {{ from {{ transform: translateY(8px); opacity: 0; }} }}"
        f" .in {{ animation: rise 0.8s {EASE} both; }}"
        + "".join(f" .in{k} {{ animation-delay: {f(0.08 * k + (0.2 if k < 3 else 2.4))}s; }}" for k in range(8))
    )
    alt = f"{C.NAME}（{C.NAME_JA}）— {C.AFFILIATION}。{C.INTRO}"
    return svg.render(height, alt), height


# ---------------------------------------------------------------------------
# 図 2：外部リンク（1 つずつリンクにするので 1 枚ずつ。幅は版によらない）
# ---------------------------------------------------------------------------


def link_chip(c: Theme, label: str) -> str:
    size, h = 14, 30
    w = text_w(label, size, bold=True) + 46
    svg = Svg(TIERS[-1], c, width=w)
    svg.add(f'<rect x="0.5" y="0.5" width="{f(w - 1)}" height="{h - 1}" rx="{(h - 1) / 2}" fill="{c.surface}" stroke="{c.line}"/>')
    svg.add(f'<circle cx="14" cy="{h / 2}" r="3.5" fill="{c.accent}"/>')
    svg.text(25, h / 2 + size * 0.36, label, size=size, weight="600")
    svg.add(f'<path d="{ARROW_NE}" transform="translate({f(w - 20)} {h / 2 - 5.5}) scale(0.9)" fill="none" stroke="{c.muted}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg.render(h, label)


# ---------------------------------------------------------------------------
# 図 3：ポートフォリオへの案内
# ---------------------------------------------------------------------------


def banner(t: Tier, c: Theme) -> tuple[str, float]:
    svg = Svg(t, c)
    p = C.PORTFOLIO
    pad = 18 if t.kind == "narrow" else 22
    btn = 40
    col = t.width - pad * 2 - btn - 16 - 42
    title = "ポートフォリオ"
    note = wrap(p["note"], t.small, col)
    stacked = t.kind == "narrow" or text_w(title, t.title, bold=True) + 14 + text_w(p["label"], t.small, mono=True) > col
    h = pad * 2 + t.title + (t.small * 1.6 if stacked else 0) + 10 + len(note) * t.small * 1.5
    svg.add(f'<rect x="0.5" y="0.5" width="{t.width - 1}" height="{f(h - 1)}" rx="12" fill="{c.surface}" stroke="{c.line}"/>')
    svg.add(f'<rect x="0" y="14" width="3" height="{f(h - 28)}" rx="1.5" fill="{c.accent}"/>')
    # 小さな地図のしるし
    ix, iy = pad + 2, pad + 2
    svg.add(f'<g fill="none" stroke="{c.accent}" stroke-width="1.8" stroke-linejoin="round">'
            f'<path d="M{ix} {iy + 4}l9 -4 10 4 9 -4v22l-9 4 -10 -4 -9 4z"/><path d="M{ix + 9} {iy}v22M{ix + 19} {iy + 4}v22"/></g>')
    x = pad + 42
    y = pad + t.title * 0.82
    svg.text(x, y, title, size=t.title, weight="700")
    if stacked:
        y += t.small * 1.6
        svg.text(x, y, p["label"], size=t.small, color=c.accent, mono=True)
    else:
        svg.text(x + text_w(title, t.title, bold=True) + 14, y, p["label"], size=t.small, color=c.accent, mono=True)
    y += t.small * 1.7 + 4
    for line in note:
        svg.text(x, y, line, size=t.small, color=c.muted)
        y += t.small * 1.5
    bx, by = t.width - pad - btn, h / 2 - btn / 2
    svg.add(f'<rect x="{f(bx)}" y="{f(by)}" width="{btn}" height="{btn}" rx="{btn / 2}" fill="{c.accent}"/>')
    svg.add(f'<path class="nudge" d="M{f(bx + 12)} {f(by + 20)}h15M{f(bx + 21)} {f(by + 14)}l6 6 -6 6" fill="none" '
            f'stroke="{c.on_accent}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    svg.css.append("@keyframes nudge { 0%, 60%, 100% { transform: translateX(0); } 30% { transform: translateX(4px); } }"
                   " .nudge { animation: nudge 2.2s ease-in-out 1s infinite; }")
    return svg.render(h, f"ポートフォリオ {p['label']}：{p['note']}"), h


# ---------------------------------------------------------------------------
# 図 4：節の見出し
# ---------------------------------------------------------------------------


def heading(t: Tier, c: Theme, num: int, title: str, note: str | None = None) -> tuple[str, float]:
    svg = Svg(t, c)
    size = {"xs": 21, "narrow": 22, "mid": 23, "wide": 23}[t.name]
    y = 18 + size
    svg.text(0, y, f"{num:02d}", size=t.small, color=c.accent, mono=True, weight="700")
    nx = text_w("00", t.small, mono=True) + 12
    svg.text(nx, y, title, size=size, weight="800")
    if note:
        tw = text_w(title, size, bold=True)
        if t.kind != "narrow" and nx + tw + 16 + text_w(note, t.small) < t.width:
            svg.text(t.width, y, note, size=t.small, color=c.muted, anchor="end")
        else:
            y += t.small * 1.7
            svg.text(nx, y, note, size=t.small, color=c.muted)
    y += 14
    svg.rule(y)
    svg.add(f'<rect x="0" y="{f(y - 1)}" width="56" height="3" rx="1.5" fill="{c.accent}" class="bar"/>')
    svg.css.append(f"@keyframes grow {{ from {{ transform: scaleX(0); }} }} .bar {{ transform-box: fill-box; animation: grow 1s {EASE} 0.3s both; }}")
    h = y + 6
    return svg.render(h, title + (f"（{note}）" if note else "")), h


# ---------------------------------------------------------------------------
# 図 5：受賞作品
# ---------------------------------------------------------------------------


def frame(t: Tier, ncol: int, col: int) -> tuple[float, float, float]:
    """カードの幅と、中身を置く左端・右端。"""
    if ncol == 1:
        return t.width, 0, t.width
    w = t.width * CARD_RATIO
    return (w, 0, w - GUTTER / 2) if col == 0 else (w, GUTTER / 2, w)


def medal(svg: Svg, x, y, s, color):
    svg.add(f'<g transform="translate({f(x)} {f(y)}) scale({f(s / 16)})" fill="{color}">'
            f'<path d="M4 0h3l2 5-3 1zM12 0H9L7 5l3 1z"/><circle cx="8" cy="10.5" r="5.5"/>'
            f'<circle cx="8" cy="10.5" r="2.4" fill="{svg.c.surface}"/></g>')


def thumb(svg: Svg, w: dict, x, y, tw, th, uid):
    c = svg.c
    if w["thumb"].startswith("draw:"):
        map_panel(svg, x, y, tw, th, uid=uid, animate=False, radius=10)
        return
    data = base64.b64encode((SRC / w["thumb"]).read_bytes()).decode()
    svg.defs.append(f'<clipPath id="th-{uid}"><rect x="{f(x)}" y="{f(y)}" width="{f(tw)}" height="{f(th)}" rx="10"/></clipPath>')
    svg.add(f'<image href="data:image/jpeg;base64,{data}" x="{f(x)}" y="{f(y)}" width="{f(tw)}" height="{f(th)}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#th-{uid})"/>')
    svg.add(f'<rect x="{f(x + 0.5)}" y="{f(y + 0.5)}" width="{f(tw - 1)}" height="{f(th - 1)}" rx="10" fill="none" stroke="{c.line}"/>')


def tags(svg: Svg, x0, y, limit, items) -> float:
    """タグを並べ、最後の行の下端を返す。"""
    t, c = svg.t, svg.c
    size = t.small
    h = size * 1.7
    x = x0
    for s in items:
        w = text_w(s, size, mono=True) + 14
        if x + w > limit and x > x0:
            x = x0
            y += h + 6
        svg.add(f'<rect x="{f(x + 0.5)}" y="{f(y + 0.5)}" width="{f(w - 1)}" height="{f(h - 1)}" rx="5" fill="none" stroke="{c.line}"/>')
        svg.text(x + 7, y + h * 0.68, s, size=size, color=c.muted, mono=True)
        x += w + 6
    return y + h


def work_card(t: Tier, c: Theme, w: dict, col: int, height: float | None = None) -> tuple[str, float]:
    ncol = t.columns
    cw, x0, x1 = frame(t, ncol, col)
    svg = Svg(t, c, width=cw)
    inner = x1 - x0
    side = t.kind == "mid"  # mid だけサムネイルを左に置く
    if side:
        tw = 240
        th = tw * 9 / 16
        thumb(svg, w, x0, 18, tw, th, w["id"])
        tx, ty, lim = x0 + tw + 22, 18, x1
    else:
        tw, th = inner, inner * 9 / 16 * (0.86 if ncol == 2 else 1)
        thumb(svg, w, x0, 18, tw, th, w["id"])
        tx, ty, lim = x0, 18 + th + 18, x1
    col_w = lim - tx
    y = ty + t.title * 0.9
    svg.text(tx, y, w["title"], size=t.title, weight="700")
    if w.get("href"):
        ax = tx + text_w(w["title"], t.title, bold=True) + 8
        svg.add(f'<path d="{ARROW_NE}" transform="translate({f(ax)} {f(y - t.title * 0.62)})" fill="none" stroke="{c.muted}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    if w.get("role"):
        y += t.small * 1.55
        svg.text(tx, y, w["role"], size=t.small, color=c.muted)
    y += t.base * 1.75
    for line in wrap(w["summary"], t.base, col_w):
        svg.text(tx, y, line, size=t.base)
        y += t.base * 1.6
    y += 4
    prize = wrap(w["prize"], t.small, col_w - 24, bold=True)
    for i, line in enumerate(prize):
        if i == 0:
            medal(svg, tx, y - t.small * 0.95, t.small * 1.1, c.accent)
        svg.text(tx + 24, y, line, size=t.small, color=c.accent, weight="700")
        y += t.small * 1.5
    y = tags(svg, tx, y + 2, lim, w["tags"])
    bottom = max(y, 18 + th) + 22
    h = max(bottom, height or 0)
    svg.rule(h - 1, x0, x1)
    return svg.render(h, f"{w['title']}：{w['summary']} {w['prize']}"), h


# ---------------------------------------------------------------------------
# 図 6：個人開発
# ---------------------------------------------------------------------------


def project_card(t: Tier, c: Theme, p: dict, col: int, height: float | None = None) -> tuple[str, float]:
    ncol = 1 if t.kind == "narrow" else 2
    cw, x0, x1 = frame(t, ncol, col)
    svg = Svg(t, c, width=cw)
    y = 20 + t.title * 0.85
    title_size = t.title - 1
    svg.text(x0, y, p["title"], size=title_size, weight="700")
    if p.get("href"):
        ax = x0 + text_w(p["title"], title_size, bold=True) + 8
        svg.add(f'<path d="{ARROW_NE}" transform="translate({f(ax)} {f(y - title_size * 0.62)})" fill="none" stroke="{c.muted}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    if p.get("lang"):
        lw = text_w(p["lang"], t.small, mono=True)
        title_end = x0 + text_w(p["title"], title_size, bold=True) + (30 if p.get("href") else 0)
        if title_end + lw + 24 > x1:
            y += t.small * 1.6
            svg.add(f'<circle cx="{f(x0 + 4)}" cy="{f(y - t.small * 0.35)}" r="4" fill="{c.accent}"/>')
            svg.text(x0 + 14, y, p["lang"], size=t.small, color=c.muted, mono=True)
        else:
            svg.add(f'<circle cx="{f(x1 - lw - 10)}" cy="{f(y - t.small * 0.35)}" r="4" fill="{c.accent}"/>')
            svg.text(x1, y, p["lang"], size=t.small, color=c.muted, mono=True, anchor="end")
    y += t.base * 1.7
    for line in wrap(p["summary"], t.base, x1 - x0):
        svg.text(x0, y, line, size=t.base, color=c.muted)
        y += t.base * 1.6
    h = max(y + 6, height or 0)
    svg.rule(h - 1, x0, x1)
    return svg.render(h, f"{p['title']}{'（' + p['lang'] + '）' if p.get('lang') else ''}：{p['summary']}"), h


# ---------------------------------------------------------------------------
# 図 7：コミュニティ・発信、技術（左に見出し、右に中身の表）
# ---------------------------------------------------------------------------


def table(t: Tier, c: Theme, rows, kind: str) -> tuple[str, float]:
    svg = Svg(t, c)
    label_w = 0 if t.kind == "narrow" else (168 if t.kind == "wide" else 150)
    y = 0
    for k, (label, items) in enumerate(rows):
        y += 16
        if label_w:
            svg.text(0, y + t.base * 0.95, label, size=t.base, weight="700")
            ix = label_w
        else:
            y += t.base * 0.95
            svg.text(0, y, label, size=t.base, weight="700")
            y += 10
            ix = 0
        if kind == "tags":
            y = tags(svg, ix, y if not label_w else y - 1, t.width, items) + 16
        else:
            yy = y + (t.base * 0.95 if label_w else t.base * 0.95)
            for it in items:
                lines = wrap(it, t.base, t.width - ix - 16)
                svg.add(f'<rect x="{f(ix)}" y="{f(yy - t.base * 0.42)}" width="7" height="2" rx="1" fill="{c.accent}"/>')
                for line in lines:
                    svg.text(ix + 16, yy, line, size=t.base, color=c.fg)
                    yy += t.base * 1.55
                yy += 2
            y = yy - t.base * 0.55 + 14
        svg.rule(y)
    h = y + 1
    title = "、".join(f"{label}：{'・'.join(items)}" for label, items in rows)
    return svg.render(h, title), h


# ---------------------------------------------------------------------------
# GitHub での活動の図（stats.py が作るまでの仮の図）
# ---------------------------------------------------------------------------


def stats_placeholder(t: Tier, c: Theme) -> str:
    svg = Svg(t, c)
    h = 96
    svg.add(f'<rect x="0.5" y="0.5" width="{t.width - 1}" height="{h - 1}" rx="12" fill="{c.surface}" stroke="{c.line}" stroke-dasharray="4 4"/>')
    svg.text(t.width / 2, h / 2 + t.small * 0.35, "GitHub Actions で毎日更新されます", size=t.small, color=c.muted, anchor="middle")
    return svg.render(h, "GitHub での活動")


# ---------------------------------------------------------------------------
# README の組み立て
# ---------------------------------------------------------------------------


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    keep = {p.name for p in OUT.glob("stats-*.svg")}
    for p in OUT.glob("*.svg"):
        if p.name not in keep:
            p.unlink()
    (OUT / "hide.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0"/>\n', encoding="utf-8")

    def write(name: str, t: Tier, th: Theme, s: str) -> None:
        (OUT / f"{name}-{t.name}-{th.name}.svg").write_text(s, encoding="utf-8")

    def emit(name: str, fn, *args) -> None:
        for t in TIERS:
            for th in THEMES:
                write(name, t, th, fn(t, th, *args)[0])

    def emit_cards(prefix: str, fn, items: list[dict], ncols) -> None:
        """同じ行のカードは高い方に高さをそろえる。"""
        for t in TIERS:
            n = ncols(t)
            for th in THEMES:
                for r in range(0, len(items), n):
                    row = items[r:r + n]
                    hs = [fn(t, th, it, k)[1] for k, it in enumerate(row)]
                    for k, it in enumerate(row):
                        write(f"{prefix}-{it['id']}", t, th, fn(t, th, it, k, max(hs))[0])

    emit("hero", hero)
    emit("portfolio", banner)
    sections = [
        ("works", 1, "受賞作品", None),
        ("projects", 2, "個人開発", None),
        ("activities", 3, "コミュニティ・発信", "企画と運営が得意です"),
        ("skills", 4, "技術", None),
        ("stats", 5, "GitHub での活動", "毎日自動で更新"),
    ]
    for key, num, title, note in sections:
        emit(f"head-{key}", heading, num, title, note)
    emit_cards("work", work_card, C.WORKS, lambda t: t.columns)
    emit_cards("project", project_card, C.PROJECTS, lambda t: 1 if t.kind == "narrow" else 2)
    emit("activities", table, C.ACTIVITIES, "list")
    emit("skills", table, C.SKILLS, "tags")
    for t in TIERS:
        for th in THEMES:
            p = OUT / f"stats-{t.name}-{th.name}.svg"
            if p.name not in keep:
                p.write_text(stats_placeholder(t, th), encoding="utf-8")
    for key, label, _ in C.LINKS:
        for th in THEMES:
            (OUT / f"link-{key}-{th.name}.svg").write_text(link_chip(th, label), encoding="utf-8")

    half = {"wide": "49.9%", "mid": "49.9%"}
    work_w = {"wide": "49.9%"}

    def card(name: str, href: str | None, alt: str, widths) -> str:
        pic = picture_set(name, alt, widths)
        return f'<a href="{escape(href)}">{pic}</a>' if href else pic

    def head(key: str, title: str) -> str:
        return f"<p>{picture_set(f'head-{key}', title)}</p>"

    links = "&nbsp;".join(
        f'<a href="{escape(href)}"><picture><source media="(prefers-color-scheme: dark)" srcset="{REL}/link-{key}-dark.svg">'
        f'<img src="{REL}/link-{key}-light.svg" height="30" alt="{escape(label)}"></picture></a>'
        for key, label, href in C.LINKS
    )
    md = [
        "<!-- このファイルは scripts/readme/build.py が生成します。直接編集せず content.py を直してください。 -->",
        f"<p>{picture_set('hero', f'{C.NAME}（{C.NAME_JA}）— {C.AFFILIATION}。{C.INTRO}')}</p>",
        f"<p>{links}</p>",
        f'<p><a href="{escape(C.PORTFOLIO["href"])}">{picture_set("portfolio", "ポートフォリオ：" + C.PORTFOLIO["note"])}</a></p>',
        head("works", "受賞作品"),
        "<p>" + "".join(card(f"work-{w['id']}", w.get("href"), f"{w['title']}：{w['summary']} {w['prize']}", work_w) for w in C.WORKS) + "</p>",
        head("projects", "個人開発"),
        "<p>" + "".join(card(f"project-{p['id']}", p.get("href"), f"{p['title']}：{p['summary']}", half) for p in C.PROJECTS) + "</p>",
        head("activities", "コミュニティ・発信"),
        f"<p>{picture_set('activities', '、'.join(f'{a}：' + '・'.join(b) for a, b in C.ACTIVITIES))}</p>",
        head("skills", "技術"),
        f"<p>{picture_set('skills', '、'.join(f'{a}：' + '・'.join(b) for a, b in C.SKILLS))}</p>",
        head("stats", "GitHub での活動"),
        f"<p>{picture_set('stats', 'GitHub での活動（過去1年のコントリビューション、公開リポジトリ、よく使う言語）')}</p>",
    ]
    (ROOT / "README.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    check()
    print(f"README.md と {len(list(OUT.glob('*.svg')))} 枚の図を書き出しました")


if __name__ == "__main__":
    build()
