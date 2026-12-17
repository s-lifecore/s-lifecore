"""build.py と stats.py で共通に使う、版・配色・文字の見積もり・SVG の組み立て。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

import fonts

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent / "src"
OUT = ROOT / "assets" / "readme"
try:
    from content import ASSET_BASE
except ImportError:
    ASSET_BASE = ""
REL = f"{ASSET_BASE}assets/readme"

# ---------------------------------------------------------------------------
# 版：プロフィール画面の本文欄の幅で 4 段階に分ける
#   画面幅 〜767px : 本文欄 = 画面幅 − 97
#   768〜1011px    : 本文欄 = 画面幅 − 385
#   1012px〜       : 本文欄 = 画面幅 − 449（上限 846）
# 本文欄 〜339 を xs、340〜499 を narrow、500〜719 を mid、720〜 を wide とし、画面幅に直したのが hide 条件。
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Tier:
    name: str
    kind: str  # 並べ方（narrow / mid / wide）
    width: int  # 描く幅
    hide: str  # この版を使わない画面幅
    base: float  # 本文の文字
    small: float  # 補足・タグの文字（いちばん縮んでも MIN_TEXT 以上）
    title: float  # カードの見出し
    columns: int  # 作品カードの列数


TIERS = [
    Tier("xs", "narrow", 300, "(min-width: 437px)", 16, 15.2, 19, 1),
    Tier("narrow", "narrow", 420, "(max-width: 436px), (min-width: 597px) and (max-width: 767px), (min-width: 885px)", 16, 15, 19, 1),
    Tier("mid", "mid", 620, "(max-width: 596px), (min-width: 768px) and (max-width: 884px), (min-width: 1169px)", 16, 15, 20, 1),
    Tier("wide", "wide", 846, "(max-width: 1168px)", 15, 14.2, 19, 2),
]

# 各版がいちばん縮むときの本文欄の幅
MIN_COLUMN = {"xs": 239, "narrow": 340, "mid": 500, "wide": 720}
MIN_TEXT = 12

# 2 列のカードは本文欄の 49.9% ずつ並べ、列の間の空きは SVG の中に持たせる
CARD_RATIO = 0.499
GUTTER = 14


@dataclass(frozen=True)
class Theme:
    name: str
    fg: str
    muted: str
    line: str
    surface: str
    accent: str
    accent_soft: str
    on_accent: str


THEMES = [
    Theme("light", "#1f2328", "#59636e", "#d1d9e0", "#f6f8fa", "#0e8a5f", "#dcf3e9", "#ffffff"),
    Theme("dark", "#e6edf3", "#9198a1", "#3d444d", "#151b23", "#3fbf8a", "#12352a", "#0d1117"),
]

SANS = (
    f"{fonts.FAMILY}, "
    '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, '
    '"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic UI", "Yu Gothic", Meiryo, '
    '"Noto Sans JP", "Noto Sans CJK JP", sans-serif'
)
MONO = f"{fonts.MONO_FAMILY}, " + 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
EASE = "cubic-bezier(0.22, 1, 0.36, 1)"

# ---------------------------------------------------------------------------
# 文字の幅の見積もり（和文は全角 1 字。欧文は広めに見積もる）
# ---------------------------------------------------------------------------


def char_w(ch: str, mono: bool = False, weight=None) -> float:
    a = fonts.advance(ch, fonts.face_of(weight, mono))
    if a is not None:
        return a
    # フォントが見つからないときの見積もり（和文は全角 1 字。欧文は広めに見積もる）
    if ord(ch) > 0x2E7F:
        return 1.0
    if mono:
        return 0.62
    if ch == " ":
        return 0.3
    if ch in "il.,:;!|'":
        return 0.3
    if ch in "frtjI()/-":
        return 0.4
    if ch in "mwMW@":
        return 0.9
    if ch.isupper():
        return 0.7
    if ch.isdigit():
        return 0.6
    return 0.57


def text_w(s: str, size: float, mono: bool = False, bold: bool = False, weight=None) -> float:
    weight = weight or (700 if bold else 400)
    w = sum(char_w(c, mono, weight) for c in s) * size
    return w if fonts.available() else w * (1.06 if int(weight) >= 600 else 1.0)


try:
    import budoux

    _PARSER = budoux.load_default_japanese_parser()
except ImportError:  # BudouX がなければ文字単位で区切る
    _PARSER = None

NO_START = set("、。，．・）」』】ー〜!?！？:：,.)")


def chunks(s: str) -> list[str]:
    """折り返してよい切れ目で分ける。"""
    if _PARSER:
        parts = _PARSER.parse(s)
    else:
        parts = re.findall(r"[A-Za-z0-9@._/+#\-]+ ?|.", s)
    out: list[str] = []
    for p in parts:
        if out and p[0] in NO_START:
            out[-1] += p
        else:
            out.append(p)
    return out


def _split_chars(c: str) -> list[str]:
    """長すぎる文節を、欧文の語はまとめたまま 1 字ずつに分ける（行頭禁則は前の字に付ける）。"""
    out: list[str] = []
    for p in re.findall(r"[A-Za-z0-9@._/+#\-]+ ?|.", c):
        if out and p[0] in NO_START:
            out[-1] += p
        else:
            out.append(p)
    return out


def wrap(s: str, size: float, limit: float, bold: bool = False) -> list[str]:
    lines: list[str] = []
    cur = ""
    queue = chunks(s)
    while queue:
        c = queue.pop(0)
        if cur and text_w(cur + c, size, bold=bold) > limit:
            # 行が短いまま折れる（または文節が 1 行に収まらない）ときは、文節を字に分けて詰める
            if (text_w(cur, size, bold=bold) < limit * 0.5 or text_w(c, size, bold=bold) > limit) and len(c) > 1:
                parts = _split_chars(c)
                if len(parts) > 1:
                    queue[:0] = parts
                    continue
            lines.append(cur.rstrip())
            cur = c.lstrip()
        elif not cur and text_w(c, size, bold=bold) > limit and len(_split_chars(c)) > 1:
            queue[:0] = _split_chars(c)
        else:
            cur += c
    if cur:
        lines.append(cur.rstrip())
    return lines


def f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(self, tier: Tier, theme: Theme, width: float | None = None):
        self.t = tier
        self.c = theme
        self.w = tier.width if width is None else width
        self.body: list[str] = []
        self.css: list[str] = []
        self.defs: list[str] = []
        self.used: dict[str, set[str]] = {}

    def use(self, s: str, weight=None, mono: bool = False) -> None:
        self.used.setdefault(fonts.face_of(weight, mono), set()).update(s)

    def add(self, s: str) -> None:
        self.body.append(s)

    def text(self, x, y, s, *, size=None, color=None, weight=None, anchor=None, mono=False, cls=None, spacing=None):
        attrs = [f'x="{f(x)}"', f'y="{f(y)}"', f'font-size="{f(size or self.t.base)}"']
        if color:
            attrs.append(f'fill="{color}"')
        if weight:
            attrs.append(f'font-weight="{weight}"')
        if anchor:
            attrs.append(f'text-anchor="{anchor}"')
        if mono:
            # <style> の text { font-family } に負けないよう、style 属性で指定する
            attrs.append(f"style='font-family: {MONO}'")
        if spacing:
            attrs.append(f'letter-spacing="{spacing}"')
        if cls:
            attrs.append(f'class="{cls}"')
        self.use(s, weight, mono)
        self.add(f"<text {' '.join(attrs)}>{escape(s)}</text>")

    def rule(self, y, x1=0.0, x2=None, color=None):
        x2 = self.w if x2 is None else x2
        self.add(f'<rect x="{f(x1)}" y="{f(y)}" width="{f(x2 - x1)}" height="1" fill="{color or self.c.line}"/>')

    def render(self, height: float, label: str, desc: str | None = None) -> str:
        css = fonts.font_face_css(self.used) + "\n" + "\n".join(self.css)
        reduce = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }" if self.css else ""
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        w, h = f(self.w), f(height)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="t" aria-describedby="d">'
            f'<title id="t">{escape(label)}</title><desc id="d">{escape(desc or label)}</desc>'
            f"<style>text {{ font-family: {SANS}; fill: {self.c.fg}; }}\n{css}\n{reduce}</style>"
            f"{defs}{''.join(self.body)}</svg>\n"
        )


def picture_set(name: str, alt: str, widths: dict[str, str] | None = None, load: str = "eager") -> str:
    """版ごとの <picture> を並べ、使わない版は大きさ 0 の hide.svg に差し替える。

    テーマの条件は別の <source> に分ける（GitHub は外観を固定した利用者向けに、
    テーマ条件を含む media を書き換えるため）。
    """
    # 最初の画面に入る図は先に、下の図は見える位置まで来てから読む（LCP の図と帯域を取り合わないように）
    extra = ' fetchpriority="high"' if load == "high" else ' loading="lazy" decoding="async"' if load == "lazy" else ""
    out = []
    for k, t in enumerate(TIERS):
        a = escape(alt) if k == 0 else ""
        w = (widths or {}).get(t.kind, "100%")
        out.append(
            f'<picture><source media="{t.hide}" srcset="{REL}/hide.svg" width="0" height="0">'
            f'<source media="(prefers-color-scheme: dark)" srcset="{REL}/{name}-{t.name}-dark.svg">'
            f'<img src="{REL}/{name}-{t.name}-light.svg" width="{w}" alt="{a}"{extra}></picture>'
        )
    return "".join(out)


def check(prefixes: list[str] | None = None) -> None:
    """どの版も、いちばん縮んだときに文字が MIN_TEXT px 以上になるかを確かめる。"""
    bad = []
    for t in TIERS:
        for p in OUT.glob(f"*-{t.name}-*.svg"):
            if prefixes and not any(p.name.startswith(n + "-") for n in prefixes):
                continue
            src = p.read_text(encoding="utf-8")
            # 2 列のカードも「描いた幅 / 本文欄の幅」の比は同じなので、版の幅で縮み方を見る
            scale = min(1.0, MIN_COLUMN[t.name] / t.width)
            sizes = [float(v) for v in re.findall(r'font-size="([0-9.]+)"', src)]
            if sizes and min(sizes) * scale < MIN_TEXT:
                bad.append(f"{p.name}: {min(sizes)}px x {scale:.3f} = {min(sizes) * scale:.2f}px")
    if bad:
        raise SystemExit("文字が小さすぎる:\n" + "\n".join(bad))
