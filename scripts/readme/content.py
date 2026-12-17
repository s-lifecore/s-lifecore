"""プロフィール README に載せる内容。文言を変えるときはこのファイルだけを直し、build.py を実行する。

- 文はそのまま図に描く。折り返しは BudouX（入っていれば）か文字単位で自動で行う。
- href が None の項目はリンクにしない。
"""

USER = "s-lifecore"

NAME = "Takumi Sudo"
NAME_JA = "須藤 拓海"
AFFILIATION = "金沢工業大学 情報工学科 3年"
INTRO = "IT技術で身近な社会の課題を解決し、安心して暮らせる社会をつくることを目指しています。"
MOTTO = "非日常を日常に"
INTERESTS = ["Civic Tech", "防災", "GIS"]

PORTFOLIO = {
    "href": "https://s-taku0502.vercel.app",
    "label": "s-taku0502.vercel.app",
    "note": "作品・活動・登壇をまとめたポートフォリオです。",
}

# 冒頭の下に並べる外部リンク（1 つずつ小さな図にする）
LINKS = [
    ("portfolio", "Portfolio", "https://s-taku0502.vercel.app"),
    ("qiita", "Qiita", "https://qiita.com/takumi1227"),
    ("note", "note", "https://note.com/link_sudo"),
    ("atcoder", "AtCoder", "https://atcoder.jp/users/s_umi"),
    ("contact", "Contact", "https://s-taku0502.vercel.app/contact"),
]

# 受賞作品（サムネイル付き）。thumb は src/ の画像、または "draw:<名前>" で build.py が描く図
WORKS = [
    {
        "id": "cityriskview",
        "title": "CityRiskView",
        "href": "https://github.com/s-lifecore/CityRiskView",
        "summary": "避難所やハザード情報を地図で示すデジタルハザードマップ。オフラインでも最後に取得した情報を表示できる。",
        "prize": "技育博2025 vol.4 フューチャーアーキテクト企業賞",
        "role": "個人開発",
        "tags": ["Next.js", "Supabase", "Mapbox", "PWA"],
        "thumb": "cityriskview.jpg",
    },
    {
        "id": "takadaka",
        "title": "高々忠敬",
        "href": "https://github.com/s-lifecore/takadaka-tadataka",
        "summary": "歩いた軌跡で地図に絵を描き、お題どおりに描けたかをAIが採点する位置情報お絵かきゲーム。",
        "prize": "技育CAMP2026 ハッカソン Vol.6 サポーターズ賞",
        "role": "5人チーム・PM",
        "tags": ["Firebase", "Groq API", "PWA"],
        "thumb": "draw:trail",
    },
]

# 個人開発の先頭に置く、キャラクターが歌うカード
MASCOT = {
    "title": "desktop-mascot",
    "href": "https://github.com/s-lifecore/desktop-mascot",
    "lang": "Electron",
    "summary": "曲に合わせて歌うミニキャラを、デスクトップに常駐させるWindowsアプリ。インストーラーと自動アップデートで配布しています。",
    "note": "アプリと同じしくみで、この図の中でも歌っています",
}

# 個人開発（サムネイルなし）
PROJECTS = [
    {
        "id": "temora",
        "title": "Temora",
        "href": "https://github.com/s-lifecore/temora",
        "lang": "Next.js",
        "summary": "参加者が案を持ち寄り、AIが判断軸ごとに照らしたうえで、みんなの承認でテーマを決めるサービス。",
    },
    {
        "id": "peek",
        "title": "peek",
        "href": "https://github.com/s-lifecore/peek",
        "lang": "Python",
        "summary": "Markdown・PDF・画像・CSV・コードなどを、ターミナルからブラウザやTUIで開けるCLIビューア。",
    },
    {
        "id": "michikusa",
        "title": "みちくさメモリー",
        "href": "https://github.com/s-lifecore/michikusa-memory",
        "lang": "Next.js",
        "summary": "AIが出すミッションで日常の散歩を冒険に変え、写真とともに「冒険の書」に残す位置情報PWA。",
    },
    {
        "id": "pref-city-api",
        "title": "japan-pref-city-api",
        "href": "https://github.com/s-lifecore/japan-pref-city-api",
        "lang": "JavaScript",
        "summary": "都道府県名から市区町村の一覧を返す、軽量なREST API。",
    },
    {
        "id": "md2pdf",
        "title": "md2pdf",
        "href": "https://github.com/s-lifecore/md2pdf",
        "lang": "Python",
        "summary": "MarkdownをPandocとXeLaTeXで日本語のPDFに変換するCLIツール。",
    },
    {
        "id": "schedule",
        "title": "schedule_adjustment",
        "href": "https://github.com/s-lifecore/schedule_adjustment",
        "lang": "React",
        "summary": "URLを共有するだけで参加できる、AI駆動で開発した日程調整アプリ。",
    },
]

# コミュニティ・発信（左に団体や種類、右に内容）
ACTIVITIES = [
    ("CirKit", ["学内ハッカソン「Hackit」の企画・運営", "新春大LT会の企画・運営", "Qiitaアドベントカレンダーの主催"]),
    ("GDGoC KIT", ["DevFest KIT 2026 の運営・司会・LT登壇"]),
    ("KIT DevelopersHub", ["メンバーとして活動"]),
    ("発信", ["Qiitaで技術記事を執筆", "技術同人誌「Tech Activity Journal」を準備中"]),
]

SKILLS = [
    ("言語", ["TypeScript", "JavaScript", "Python"]),
    ("フロントエンド", ["Next.js", "React", "Vite", "Tailwind CSS", "PWA"]),
    ("バックエンド", ["Supabase", "PostGIS", "Firebase", "Convex", "Node.js"]),
    ("地図・GIS", ["Mapbox GL JS", "位置情報・GPS"]),
    ("アプリ", ["Electron"]),
    ("AI", ["Claude API", "Groq API", "Gemini API"]),
    ("インフラ", ["Vercel", "Docker", "GitHub Actions"]),
]

# Qiita の最新記事（qiita.py が毎日取ってくる）
QIITA_USER = "takumi1227"
QIITA_COUNT = 3

# 冒頭の地図の季節（build.py が実行した日の日本時間で決める）
PLACE = "金沢"

# 図の置き場所。空なら README からの相対パス（GitHub が raw.githubusercontent.com へ転送する）。
# 例："https://raw.githubusercontent.com/s-lifecore/s-lifecore/main/" にすると転送を 1 回省ける。
# 変えたら DevTools で LCP を測り比べて、速いほうを残す。
ASSET_BASE = ""
