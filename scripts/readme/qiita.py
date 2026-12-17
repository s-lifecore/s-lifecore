"""Qiita の最新記事を取ってきて src/qiita.json に保存する。GitHub Actions で毎日実行する。

    python scripts/readme/qiita.py

- Qiita API v2 の公開エンドポイントを使う（トークンなしで 1 時間 60 回まで）。QIITA_TOKEN があれば使う。
- 取れなかったときは、前回の src/qiita.json をそのまま残す。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

from content import QIITA_USER, QIITA_COUNT

SRC = Path(__file__).resolve().parent / "src"


def main() -> None:
    url = f"https://qiita.com/api/v2/users/{QIITA_USER}/items?page=1&per_page={QIITA_COUNT}"
    headers = {"User-Agent": "profile-readme"}
    if os.environ.get("QIITA_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['QIITA_TOKEN']}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            items = json.load(r)
    except Exception as e:  # 取れなくても README の更新は止めない
        print(f"Qiita の記事を取得できませんでした（前回の内容を使います）: {e}", file=sys.stderr)
        return
    out = [
        {
            "title": it["title"],
            "url": it["url"],
            "date": it["created_at"][:10],
            "likes": it.get("likes_count", 0),
            "stocks": it.get("stocks_count", 0),
            "tags": [t["name"] for t in it.get("tags", [])][:3],
        }
        for it in items
    ]
    SRC.mkdir(exist_ok=True)
    (SRC / "qiita.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out)} 件の記事を src/qiita.json に保存しました", file=sys.stderr)


if __name__ == "__main__":
    main()
