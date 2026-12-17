"""文字の幅を実際のフォントで測り、SVG ごとに使う字だけのフォント（woff2）を作って埋め込む。

フォントは Noto Sans CJK JP（SIL Open Font License）。GitHub Actions では apt の fonts-noto-cjk から読む。
見つからないときは、幅を見積もりで計算し、埋め込みもしない（端末のフォントで表示される）。
"""

from __future__ import annotations

import base64
import io
import os
from functools import lru_cache
from pathlib import Path

# 書体の名前 → （ファイル名, コレクション内の番号, CSS の font-weight）
FACES = {
    "r": ("NotoSansCJK-Regular.ttc", 0, 400),
    "b": ("NotoSansCJK-Bold.ttc", 0, 700),
    "k": ("NotoSansCJK-Black.ttc", 0, 800),
    "m": ("NotoSansCJK-Regular.ttc", 5, 400),  # Noto Sans Mono CJK JP
}
FAMILY = "ReadmeSans"
MONO_FAMILY = "ReadmeMono"

DIRS = [
    os.environ.get("README_FONT_DIR", ""),
    "/usr/share/fonts/opentype/noto",
    "/usr/share/fonts/noto-cjk",
    "/usr/share/fonts/google-noto-cjk",
    str(Path(__file__).resolve().parent / "fonts"),
]


def face_of(weight: str | int | None, mono: bool) -> str:
    if mono:
        return "m"
    w = int(weight or 400)
    return "k" if w >= 800 else "b" if w >= 600 else "r"


@lru_cache(maxsize=None)
def _path(name: str) -> Path | None:
    for d in DIRS:
        if d and (Path(d) / name).exists():
            return Path(d) / name
    return None


def available() -> bool:
    return all(_path(f) for f, _, _ in FACES.values())


@lru_cache(maxsize=None)
def _font(face: str):
    from fontTools.ttLib import TTFont

    file, idx, _ = FACES[face]
    return TTFont(str(_path(file)), fontNumber=idx, lazy=True)


@lru_cache(maxsize=None)
def _metrics(face: str) -> tuple[dict[int, float], float]:
    font = _font(face)
    upem = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    hmtx = font["hmtx"].metrics
    widths = {cp: hmtx[g][0] / upem for cp, g in cmap.items() if g in hmtx}
    return widths, widths.get(0x3042, 1.0)


def advance(ch: str, face: str) -> float | None:
    if not available():
        return None
    widths, fallback = _metrics(face)
    return widths.get(ord(ch), fallback)


@lru_cache(maxsize=None)
def _base(face: str) -> bytes:
    """全体で使いそうな字だけに先に絞ったフォント（SVG ごとの切り出しを速くするため）。"""
    from fontTools import subset

    here = Path(__file__).resolve().parent
    chars = set(chr(c) for c in range(0x20, 0x7F))
    chars |= set("、。・「」『』（）〜ー…“”←→↗♥％：｜　")
    for p in list(here.glob("*.py")) + list((here / "src").glob("*.json")):
        chars |= set(p.read_text(encoding="utf-8"))
    chars = {c for c in chars if c.isprintable()}
    file, idx, _ = FACES[face]
    font = subset.load_font(str(_path(file)), subset.Options(font_number=idx))
    opts = subset.Options()
    opts.layout_features = ["kern", "palt"] if face != "m" else []
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


@lru_cache(maxsize=4096)
def woff2(face: str, text: str) -> str:
    from fontTools import subset
    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(_base(face)))
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6]  # 著作権表示とライセンスの名前は残す
    opts.hinting = False
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def font_face_css(used: dict[str, set[str]]) -> str:
    """SVG の中で使った字ごとの @font-face。"""
    if not available():
        return ""
    out = []
    for face, chars in sorted(used.items()):
        text = "".join(sorted(c for c in chars if c.strip()))
        if not text:
            continue
        family = MONO_FAMILY if face == "m" else FAMILY
        weight = FACES[face][2]
        out.append(
            f"@font-face {{ font-family: {family}; font-weight: {weight}; font-style: normal; font-display: swap; "
            f"src: url(data:font/woff2;base64,{woff2(face, text)}) format('woff2'); }}"
        )
    return "\n".join(out)
