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

from common import OUT, THEMES, TIERS, Svg, Theme, Tier, check, f, text_w
from content import USER

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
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
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cc["contributionCalendar"]["weeks"]]
    return {
        "contributions": cc["contributionCalendar"]["totalContributions"] - cc["restrictedContributionsCount"],
        "commits": sum(r["contributions"]["totalCount"] for r in cc["commitContributionsByRepository"] if not r["repository"]["isPrivate"]),
        "repos": u["repositories"]["totalCount"],
        "weeks": weeks[-52:],
        "langs": top,
    }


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
    # 週ごとのコントリビューション（52 週）
    svg.text(0, y, "週ごとのコントリビューション", size=t.small, weight="700")
    y += 12
    bh = 54
    wk = s["weeks"] or [0]
    mx = max(wk) or 1
    step = W / len(wk)
    bw = max(1.5, step - (2 if step > 6 else 1))
    for i, v in enumerate(wk):
        h = max(2, bh * v / mx) if v else 2
        op = 1 if v else 0.25
        svg.add(f'<rect x="{f(i * step)}" y="{f(y + bh - h)}" width="{f(bw)}" height="{f(h)}" rx="1" fill="{c.accent if v else c.line}" opacity="{op}" class="wb" style="animation-delay:{f(0.01 * i)}s"/>')
    y += bh + 30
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
    svg.css.append("@keyframes up { from { transform: scaleY(0); } } .wb { transform-box: fill-box; transform-origin: bottom; animation: up 0.8s cubic-bezier(0.22, 1, 0.36, 1) both; }")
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
