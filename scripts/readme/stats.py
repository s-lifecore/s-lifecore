"""GitHub での活動の図（assets/readme/stats-*.svg）を作る。GitHub Actions で毎日実行する。

    GITHUB_TOKEN=... python scripts/readme/stats.py

数えるのは公開の活動だけ。言語の割合は、自分の公開リポジトリとコミットした公開リポジトリのコード量。
"""

from __future__ import annotations

import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

import math

from common import OUT, THEMES, TIERS, Svg, Theme, Tier, check, f, text_w
from mapart import _terrain_paths, terrain
from content import USER

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { firstDay contributionDays { contributionCount } } }
      restrictedContributionsCount
      commitContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    repositoriesContributedTo(contributionTypes: [COMMIT], includeUserRepositories: false, first: 100) {
      nodes { isPrivate languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
  }
}
"""

TOP = 6
SHADES = [1.0, 0.78, 0.6, 0.45, 0.34, 0.25, 0.18]  # 言語の棒は色相ではなくアクセント色の濃淡で分ける


def fetch() -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    u = data["data"]["user"]
    langs: Counter[str] = Counter()
    repos = u["repositories"]["nodes"] + [r for r in u["repositoriesContributedTo"]["nodes"] if not r["isPrivate"]]
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    total = sum(langs.values()) or 1
    top = [(n, s / total) for n, s in langs.most_common(TOP)]
    rest = 1 - sum(p for _, p in top)
    if rest > 0.005:
        top.append(("その他", rest))
    cc = u["contributionsCollection"]
    weeks = [{"start": w["firstDay"], "count": sum(d["contributionCount"] for d in w["contributionDays"])}
             for w in cc["contributionCalendar"]["weeks"]]
    return {
        "contributions": cc["contributionCalendar"]["totalContributions"] - cc["restrictedContributionsCount"],
        "commits": sum(r["contributions"]["totalCount"] for r in cc["commitContributionsByRepository"] if not r["repository"]["isPrivate"]),
        "repos": u["repositories"]["totalCount"],
        "weeks": weeks[-52:],
        "langs": top,
    }


def route(svg: Svg, y: float, weeks: list[dict]) -> float:
    t, c = svg.t, svg.c
    W = t.width
    svg.text(0, y, "1年の道のり", size=t.small, weight="700")
    total = sum(w["count"] for w in weeks)
    svg.text(W, y, f"1週＝1地点・円の大きさがその週の量", size=t.small, color=c.muted, anchor="end") if t.kind != "narrow" else None
    y += 12
    rows, per = 4, 13
    weeks = weeks[-rows * per:]
    row_h = {"xs": 58, "narrow": 62, "mid": 66, "wide": 70}[t.name]
    pad_x = row_h / 2 + 12
    h = rows * row_h + 18
    top = y
    # 背景は地図のパネル（等高線だけ）
    svg.add(f'<rect x="0" y="{f(top)}" width="{W}" height="{f(h)}" rx="12" fill="{c.surface}"/>')
    if terrain():
        thin, thick = _terrain_paths(0, top, W, h)
        svg.defs.append(f'<clipPath id="rc"><rect x="0" y="{f(top)}" width="{W}" height="{f(h)}" rx="12"/></clipPath>')
        svg.add(f'<g clip-path="url(#rc)" opacity="0.7"><path d="{" ".join(thin)}" fill="none" stroke="{c.muted}" stroke-opacity="0.25" stroke-width="0.8"/>'
                f'<path d="{" ".join(thick)}" fill="none" stroke="{c.muted}" stroke-opacity="0.4" stroke-width="1.2"/></g>')
    svg.add(f'<rect x="0.5" y="{f(top + 0.5)}" width="{W - 1}" height="{f(h - 1)}" rx="12" fill="none" stroke="{c.line}"/>')
    step = (W - pad_x * 2) / (per - 1)
    pts = []
    for i in range(len(weeks)):
        r, k = divmod(i, per)
        x = pad_x + (k if r % 2 == 0 else per - 1 - k) * step
        pts.append((x, top + 26 + r * row_h + row_h * 0.35))
    # 道（行の端は半円でつなぐ）
    d = f"M{f(pts[0][0])} {f(pts[0][1])}"
    for i in range(1, len(pts)):
        (x0, y0), (x1, y1) = pts[i - 1], pts[i]
        if y1 != y0:
            sweep = 1 if x0 > W / 2 else 0
            d += f" A {f((y1 - y0) / 2)} {f((y1 - y0) / 2)} 0 0 {sweep} {f(x1)} {f(y1)}"
        else:
            d += f" L {f(x1)} {f(y1)}"
    svg.add(f'<path d="{d}" fill="none" stroke="{c.line}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
    svg.add(f'<path d="{d}" pathLength="1" fill="none" stroke="{c.accent}" stroke-width="2.5" stroke-linecap="round" '
            f'stroke-linejoin="round" stroke-dasharray="1 0" class="road"/>')
    mx = max((w["count"] for w in weeks), default=0) or 1
    last_month = None
    for i, (w, (x, yy)) in enumerate(zip(weeks, pts)):
        v = w["count"]
        month = int(w["start"][5:7])
        if month != last_month:
            if last_month is not None or i == 0:
                svg.text(x, yy - 14, f"{month}月", size=t.small, color=c.muted, anchor="middle")
            last_month = month
        if v:
            r = 2.6 + 6 * math.sqrt(v / mx)
            svg.add(f'<circle cx="{f(x)}" cy="{f(yy)}" r="{f(r)}" fill="{c.accent}" fill-opacity="0.85" class="dot" style="animation-delay:{f(0.4 + 2.4 * i / len(pts))}s"/>')
        else:
            svg.add(f'<circle cx="{f(x)}" cy="{f(yy)}" r="2.4" fill="{c.surface}" stroke="{c.muted}" stroke-opacity="0.6"/>')
    px, py = pts[-1]
    svg.add(f'<g class="pin"><path d="M{f(px)} {f(py - 4)} c -2 -6 -8 -9 -8 -15 a 8 8 0 0 1 16 0 c 0 6 -6 9 -8 15z" fill="{c.fg}"/>'
            f'<circle cx="{f(px)}" cy="{f(py - 19)}" r="3" fill="{c.surface}"/></g>')
    lx = px - 14 if px > W / 2 else px + 14
    svg.text(lx, py + 18, "今週", size=t.small, weight="700", anchor="end" if px > W / 2 else "start")
    svg.css.append(
        "@keyframes road { from { stroke-dasharray: 0 1; } } .road { animation: road 2.8s ease-in-out 0.3s both; }"
        "@keyframes dot { from { transform: scale(0); } } .dot { transform-box: fill-box; transform-origin: center; animation: dot 0.5s cubic-bezier(0.22, 1, 0.36, 1) both; }"
        "@keyframes pin { from { transform: translateY(-16px); opacity: 0; } } .pin { animation: pin 0.7s cubic-bezier(0.22, 1, 0.36, 1) 3.1s both; }"
    )
    _ = total
    return top + h + 30


def draw(t: Tier, c: Theme, s: dict) -> str:
    svg = Svg(t, c)
    W = t.width
    nums = [(f"{s['contributions']:,}", "コントリビューション", "過去1年・公開分"),
            (f"{s['commits']:,}", "コミット", "過去1年・公開分"),
            (str(s["repos"]), "公開リポジトリ", "フォークを除く")]
    big = {"xs": 26, "narrow": 28, "mid": 30, "wide": 32}[t.name]
    y = 8
    if t.kind == "narrow":
        for k, (n, label, note) in enumerate(nums):
            svg.text(0, y + big, n, size=big, weight="800", color=c.accent if k == 0 else None)
            svg.text(text_w(n, big, bold=True) + 12, y + big - 2, label, size=t.small, weight="700")
            y += big + 14
        y += 18
    else:
        cw = W / 3
        for k, (n, label, note) in enumerate(nums):
            x = k * cw + (0 if k == 0 else 18)
            if k:
                svg.add(f'<rect x="{f(k * cw)}" y="{y}" width="1" height="{f(big + t.small * 3.4)}" fill="{c.line}"/>')
            svg.text(x, y + big, n, size=big, weight="800", color=c.accent if k == 0 else None)
            svg.text(x, y + big + t.small * 1.7, label, size=t.small, weight="700")
            svg.text(x, y + big + t.small * 3.2, note, size=t.small, color=c.muted)
        y += big + t.small * 3.4 + 26
    # 1 年の道のり：52 週を地図の上の 1 本の道にして、今週の位置にピンを立てる
    y = route(svg, y, s["weeks"])
    # 言語
    svg.text(0, y, "よく使う言語", size=t.small, weight="700")
    if t.kind != "narrow":
        svg.text(W, y, "公開リポジトリのコード量", size=t.small, color=c.muted, anchor="end")
    y += 12
    x = 0
    for k, (name, p) in enumerate(s["langs"]):
        w = W * p
        svg.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(max(0, w - 2))}" height="10" rx="2" fill="{c.accent}" fill-opacity="{SHADES[k]}"/>')
        x += w
    y += 10 + t.small * 2
    ncol = 1 if t.name == "xs" else 2 if t.kind != "wide" else 3
    cw = W / ncol
    for k, (name, p) in enumerate(s["langs"]):
        cx, cy = (k % ncol) * cw, y + (k // ncol) * t.small * 1.9
        svg.add(f'<rect x="{f(cx)}" y="{f(cy - t.small * 0.75)}" width="10" height="10" rx="2" fill="{c.accent}" fill-opacity="{SHADES[k]}"/>')
        svg.text(cx + 18, cy, name, size=t.small)
        svg.text(cx + cw - 24 if ncol > 1 else W, cy, f"{p * 100:.1f}%", size=t.small, color=c.muted, anchor="end")
    y += ((len(s["langs"]) - 1) // ncol + 1) * t.small * 1.9
    jst = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    svg.text(W, y + 4, f"更新 {jst}", size=t.small, color=c.muted, anchor="end")
    return svg.render(y + 12, f"GitHub での活動：過去1年のコントリビューション {s['contributions']}、公開リポジトリ {s['repos']}")


def main() -> None:
    s = fetch()
    for t in TIERS:
        for th in THEMES:
            (OUT / f"stats-{t.name}-{th.name}.svg").write_text(draw(t, th, s), encoding="utf-8")
    check(["stats"])
    print("stats-*.svg を更新しました")


if __name__ == "__main__":
    main()
