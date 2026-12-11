# tools

サイトの表記や画像をまとめて更新するためのスクリプトです。リポジトリのフォルダ（`nekzuk.github.io`）で実行します。

## 対応OSの切り替え（Mac 版を出すとき）

1. `tools/platforms.json` を開く。
2. `labels.mac` の `TODO` の部分を、Mac 版の動作環境に書き換える。
   - `range_ja` / `range_en`：価格の横や OGP 画像に出す短い表記（例：`macOS`）
   - `spec_ja` / `spec_en`：動作環境の表の OS 行に出す表記（例：`macOS 14以降` / `macOS 14 or later`）。なければ `range_*` を使う
   - `note_ja` / `note_en`：動作環境の表の OS 行に小さい字で添える注記（例：Windows の `64bit`）。なくてもよい
   - `ld`：構造化データの `operatingSystem` に入る表記（例：`macOS 14`）
3. `products` で、Mac 版を出す製品を `["windows", "mac"]` にする。
4. Mac 版を1つでも出したら、`site` も `["windows", "mac"]` にする（トップページ全体の説明文と「Windows」の表示が変わる）。
5. 次を順に実行する。

```
python tools/platforms.py            # 変わるファイルを確認（まだ書き換えない）
python tools/platforms.py --apply    # 書き換える
python tools/platforms.py --check    # 取りこぼしがないか確認
python tools/make_og.py              # OGP 画像のフッターの対応OSも更新
```

`["windows"]` に戻して同じ手順を実行すると、元の表記に戻ります。

### 自動で書き換わるもの
- スペック表の OS 行（OS ごとに `<dd>` を1つずつ並べる）、冒頭の価格行、ダウンロード欄の対応OS
- 体験版欄の「製品名 / Windows」
- 説明文・タイトル・メタ情報・構造化データの「Windows向け」「for Windows」などの言い回し
- 構造化データの `operatingSystem`
- トップページ：製品一覧の構造化データ（製品ごと）、サイト全体の説明文、冒頭の「Windows」の表示
- OGP 画像のフッター（`make_og.py` を実行したとき）

### 手作業が必要なもの
- 動作環境の表を OS ごとの列にする作業：`<dl class="by-os">` にして見出し行（`spec-head`）を足し、OS 以外の行（本体容量・GPU など）を OS ごとの `<dd>` に分ける。共通の行は `<dd class="both">`。AutoMosaic（画像）のページが見本
- トップページの製品カードの「対応OS」と、お知らせ欄
- トップページ用 OGP 画像の文言（`make_og_home.py` の中）
- 英語の文中に「on Windows」「for Windows」と書くと Mac 対応時に書き換わる。意図しない場合は「on a Windows PC」など別の言い回しにする
- Mac 版のダウンロードリンク・購入リンク（体験版・購入欄）
- Mac の画面写真、Mac 固有の注意事項、よくある質問の Mac に関する質問
- 新しい言い回しで「Windows」を書き足したとき：`--check` に出たら、`platforms.py` の `PROSE` に言い回しを足すか、既存の言い回しに合わせる

## OGP 画像

- `python tools/make_og.py`：製品ページ用（`assets/og/<製品>_ja.png` / `_en.png`）。キャッチコピーは各ページの h1 と同じ。ページの h1 を変えたらスクリプト内の文言も直す。
- `python tools/make_og_home.py`：トップページ・規約・プライバシー用（`assets/og/index_ja.png` / `_en.png`）。
- note などは画像の左右を切って表示します（note は中央の約 926px 幅だけが見える）。そのためアイコンと文字は左右 160px より内側に収めています（`make_og.py` の `SIDE`、`make_og_home.py` の `M`）。幅に収まらない文言は文字が小さくなります。
- Pillow と、Windows 標準のフォント（Noto Sans JP、游ゴシック）を使います。
- X（旧Twitter）は画像を1週間ほどキャッシュするため、差し替えてもすぐには反映されないことがあります。
