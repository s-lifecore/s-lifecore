# プロフィール README の作り方

`README.md` と `assets/readme/*.svg` はスクリプトが生成します。直接は編集しません。

```sh
pip install budoux                     # 任意。和文をことばの切れ目で折り返す
python scripts/readme/build.py         # README と図を書き出す
```

- **載せる内容は `content.py` だけ**にまとめています。作品・個人開発・活動・技術を足すときはここを直して `build.py` を実行します。
- GitHub での活動の図（`stats-*.svg`）は `.github/workflows/update-stats.yml` が毎日 `stats.py` で作り直します。初回は Actions タブから手動実行（Run workflow）すると、すぐに仮の図が置き換わります。

## しくみ

- どの図も「ライト・ダーク × 本文欄の幅 4 段階（xs 300 / narrow 420 / mid 620 / wide 846px）」の 8 枚を用意し、`<picture>` で 1 枚だけ表示します。使わない幅の版は大きさ 0 の `hide.svg` に差し替えます。
- テーマの条件は別の `<source>` に分けています（GitHub は外観を固定した利用者向けに、テーマ条件を含む `media` を書き換えるため）。
- 受賞作品は PC 幅で 2 列、個人開発は mid 以上で 2 列。同じ行のカードは高さをそろえます。
- 動き：地図の上を歩いた軌跡（りんご）が描かれてピンが落ち、ひとことがタイプされ、見出しの下線が伸びます。OS で「視差効果を減らす」を選んでいる人には動きを止めます。隠す側の状態はアニメーションの `from` にだけ書くので、動きを止めても全部見えます。
- `build.py` の最後に、どの版も最も縮んだときに文字が 12px 以上になるかを確かめます。

## 素材

- `src/cityriskview.jpg`：CityRiskView の OGP 画像を 640×360 に縮めたもの。SVG に埋め込みます（README の SVG からは外部画像を読めないため）。
- 高々忠敬のサムネイルは `build.py` が地図と軌跡を描きます（`thumb: "draw:trail"`）。
