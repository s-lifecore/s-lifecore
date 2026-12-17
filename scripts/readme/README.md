# プロフィール README の作り方

`README.md` と `assets/readme/*.svg` はスクリプトが生成します。直接は編集しません。
**ふだんは GitHub Actions（`.github/workflows/update-readme.yml`）が毎日 12 時と、`scripts/readme/` を push したときに全部作り直します。**

```sh
# 手元で作るとき（Linux / WSL。Noto Sans CJK が要る）
sudo apt-get install fonts-noto-cjk fonts-noto-cjk-extra
pip install fonttools brotli budoux pillow
python scripts/readme/terrain.py   # 一度だけ：金沢周辺の等高線（国土地理院）
python scripts/readme/qiita.py     # Qiita の最新記事
GITHUB_TOKEN=$(gh auth token) python scripts/readme/stats.py
python scripts/readme/build.py
npx svgo@3 -q -f assets/readme --config svgo.config.mjs   # 任意：軽くする
```

- **載せる内容は `content.py` だけ**にまとめています。
- Windows で Noto Sans CJK が見つからないときも動きますが、文字幅は見積もりになり、フォントは埋め込まれません（Actions で作り直されます）。

## ファイル

| ファイル | 役目 |
|---|---|
| `content.py` | 載せる内容（作品・個人開発・活動・技術・リンク・Qiita のユーザー名） |
| `build.py` | README と図を書き出す |
| `common.py` | 版（幅 4 段階）・配色・折り返し・SVG の組み立て |
| `fonts.py` | 実際のフォントで文字幅を測り、SVG ごとに使う字だけの woff2 を埋め込む |
| `mapart.py` | 地図（等高線・軌跡・ピン・歩く人・季節・光の帯・紙の質感） |
| `mascot.py` | desktop-mascot のキャラクターを歌わせる |
| `stats.py` | GitHub での活動（数字・1 年の道のり・言語） |
| `qiita.py` | Qiita の最新記事を `src/qiita.json` に保存 |
| `terrain.py` | 国土地理院の標高タイルから等高線を作り `src/terrain.json` に保存 |

## 見どころ

- **フォントの埋め込み**：Noto Sans CJK JP（SIL OFL）を、その図で使う字だけに絞って埋め込みます。どの端末でも同じ書体・同じ折り返しになります。幅はフォントの実寸で測ります。
- **冒頭の地図**：金沢周辺の実際の等高線の上で、歩いた軌跡（りんご）が描かれ、ピンが落ち、人が歩き続けます。光の帯がときどき等高線をなぞり、実行した日の季節（冬は雪・春は桜・夏はほたる・秋は落ち葉）が舞います。
- **desktop-mascot**：アプリと同じく、立ち絵の上にまぶたと口を描き足して、まばたき・口パク・拍に合わせたゆれ・音符を CSS で動かします。目と口の位置は `src/mascot/characters.json`。
- **1 年の道のり**：52 週を 1 本の道にして、週ごとの量を円の大きさで表し、今週の位置にピンを立てます。
- **最新の記事**：Qiita の新しい 3 件。記事ごとにリンクにしています。取れなかった日は前回の内容のままです。
- OS で「視差効果を減らす」を選んでいる人には、すべての動きを止めます（季節の粒と歩く人は隠します）。隠す側の状態はアニメーションの始まり（from）にだけ書くので、止めても文字はすべて見えます。
- 各 SVG に `<title>` と `<desc>` を入れ、読み上げでも内容が伝わるようにしています。
- 画像は WebP で埋め込み、最後に svgo で軽くします（id の付け替えやスタイルの書き換えはしない設定）。

## しくみ

- どの図も「ライト・ダーク × 本文欄の幅 4 段階（xs 300 / narrow 420 / mid 620 / wide 846px）」の 8 枚を用意し、`<picture>` で 1 枚だけ表示します。使わない幅の版は大きさ 0 の `hide.svg` に差し替えます。
- テーマの条件は別の `<source>` に分けています（GitHub は外観を固定した利用者向けに、テーマ条件を含む `media` を書き換えるため）。
- README の SVG は画像として表示されるので、JavaScript・外部ファイル・ホバーは使えません。リンクはカードごとに画像を分けて付けています。
- `build.py` の最後に、どの版も最も縮んだときに文字が 12px 以上になるかを確かめます。

## 出典・素材

- 地形：国土地理院 標高タイル（図の中に「地形：国土地理院」と表示）
- フォント：Noto Sans CJK JP / Noto Sans Mono CJK JP（SIL Open Font License 1.1）
- `src/cityriskview.jpg`：CityRiskView の OGP 画像を縮めたもの
- `src/mascot/`：desktop-mascot のキャラクター（オリジナル）
