"""金沢周辺の等高線を国土地理院の標高タイルから作り、src/terrain.json に保存する。

    python scripts/readme/terrain.py

- 使うのは地理院タイルの「標高タイル（DEM10B, テキスト形式）」。出典：国土地理院（図の中にも表示する）。
- 一度作れば十分なので、GitHub Actions では src/terrain.json がないときだけ実行する。
- できた線は 0〜1 に正規化した座標で保存し、build.py が図の大きさに合わせて描く。
"""

from __future__ import annotations

import json
import math
import sys
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"

# 金沢駅〜卯辰山・医王山の手前まで（西に海岸線、東に丘陵）
BBOX = (136.56, 36.50, 136.80, 36.64)  # 西, 南, 東, 北
ZOOM = 13
STEP = 3  # 標高の格子を間引く（256 / 3 ≒ 85 点 / タイル）
LEVELS = [0, 20, 40, 60, 80, 100, 150, 200, 250, 300, 400, 500, 600, 700, 800]
INDEX = {0, 100, 200, 500}  # 太く描く計曲線
URL = "https://cyberjapandata.gsi.go.jp/xyz/dem/{z}/{x}/{y}.txt"


def tile_xy(lon: float, lat: float, z: int) -> tuple[float, float]:
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def fetch_grid() -> tuple[list[list[float | None]], tuple[float, float, float, float]]:
    w, s, e, n = BBOX
    x0, y0 = tile_xy(w, n, ZOOM)
    x1, y1 = tile_xy(e, s, ZOOM)
    tx0, ty0, tx1, ty1 = int(x0), int(y0), int(x1), int(y1)
    rows: list[list[float | None]] = []
    for ty in range(ty0, ty1 + 1):
        band: list[list[float | None]] | None = None
        for tx in range(tx0, tx1 + 1):
            with urllib.request.urlopen(URL.format(z=ZOOM, x=tx, y=ty), timeout=30) as r:
                text = r.read().decode()
            tile = [[None if v == "e" else float(v) for v in line.split(",")] for line in text.strip().splitlines()]
            if band is None:
                band = [row[:] for row in tile]
            else:
                for i, row in enumerate(tile):
                    band[i].extend(row)
        rows.extend(band or [])
    # タイル全体の格子から、BBOX の範囲だけを切り出して間引く
    px0, py0 = int((x0 - tx0) * 256), int((y0 - ty0) * 256)
    px1, py1 = int((x1 - tx0) * 256), int((y1 - ty0) * 256)
    grid = [row[px0:px1:STEP] for row in rows[py0:py1:STEP]]
    return grid, (px0, py0, px1, py1)


def marching_squares(grid, level):
    """格子の値から、level の等値線の線分をつなげた折れ線の一覧を返す（座標は格子の単位）。"""
    h, w = len(grid), len(grid[0])

    def v(i, j):
        x = grid[i][j]
        return -1.0 if x is None else x  # 海などの欠測は 0m より下とみなす

    segs = []
    for i in range(h - 1):
        for j in range(w - 1):
            a, b, c, d = v(i, j), v(i, j + 1), v(i + 1, j + 1), v(i + 1, j)
            idx = (a > level) | (b > level) << 1 | (c > level) << 2 | (d > level) << 3
            if idx in (0, 15):
                continue

            def lerp(p, q, vp, vq):
                t = 0.5 if vq == vp else (level - vp) / (vq - vp)
                return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

            top = lerp((j, i), (j + 1, i), a, b)
            right = lerp((j + 1, i), (j + 1, i + 1), b, c)
            bottom = lerp((j, i + 1), (j + 1, i + 1), d, c)
            left = lerp((j, i), (j, i + 1), a, d)
            table = {
                1: [(left, top)], 2: [(top, right)], 3: [(left, right)], 4: [(right, bottom)],
                5: [(left, top), (right, bottom)], 6: [(top, bottom)], 7: [(left, bottom)],
                8: [(bottom, left)], 9: [(bottom, top)], 10: [(top, right), (bottom, left)],
                11: [(bottom, right)], 12: [(right, left)], 13: [(right, top)], 14: [(top, left)],
            }
            segs.extend(table[idx])
    return join(segs)


def join(segs):
    """端点が一致する線分をつないで折れ線にする。"""
    key = lambda p: (round(p[0], 4), round(p[1], 4))
    ends: dict = {}
    for k, (p, q) in enumerate(segs):
        ends.setdefault(key(p), []).append((k, 0))
        ends.setdefault(key(q), []).append((k, 1))
    used = [False] * len(segs)
    lines = []
    for k in range(len(segs)):
        if used[k]:
            continue
        used[k] = True
        line = [segs[k][0], segs[k][1]]
        for forward in (True, False):
            while True:
                tip = line[-1] if forward else line[0]
                nxt = None
                for m, side in ends.get(key(tip), []):
                    if not used[m]:
                        nxt = (m, side)
                        break
                if not nxt:
                    break
                m, side = nxt
                used[m] = True
                other = segs[m][1 - side]
                if forward:
                    line.append(other)
                else:
                    line.insert(0, other)
        lines.append(line)
    return lines


def simplify(pts, tol):
    """Ramer–Douglas–Peucker で点を減らす。"""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-9
    best, idx = 0.0, 0
    for k in range(1, len(pts) - 1):
        x, y = pts[k]
        dist = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm
        if dist > best:
            best, idx = dist, k
    if best <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[: idx + 1], tol)[:-1] + simplify(pts[idx:], tol)


def build_lines(grid) -> dict:
    h, w = len(grid), len(grid[0])
    out = []
    for level in LEVELS:
        for line in marching_squares(grid, level):
            if len(line) < 6:  # 小さすぎる島は描かない
                continue
            xs, ys = [p[0] for p in line], [p[1] for p in line]
            if max(max(xs) - min(xs), max(ys) - min(ys)) < 0.03 * max(w, h):  # 小さな起伏は省く
                continue
            pts = simplify(line, 0.6)
            out.append({
                "level": level,
                "index": level in INDEX,
                "pts": [[round(x / (w - 1), 4), round(y / (h - 1), 4)] for x, y in pts],
            })
    return {"aspect": round((w - 1) / (h - 1), 4), "levels": LEVELS, "lines": out}


def main() -> None:
    grid, _ = fetch_grid()
    data = build_lines(grid)
    data["source"] = "国土地理院 標高タイル（DEM10B）"
    data["bbox"] = BBOX
    SRC.mkdir(exist_ok=True)
    (SRC / "terrain.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(data['lines'])} 本の等高線を src/terrain.json に保存しました", file=sys.stderr)


if __name__ == "__main__":
    main()
