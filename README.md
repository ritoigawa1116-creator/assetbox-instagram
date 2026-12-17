# アセットボックス Instagram 自動投稿

- 毎朝7:30（日本時間）に GitHub Actions が動き、投稿管理表（Googleスプレッドシート）の「今日」の行を投稿します。
- ステータスが「保留」「修正依頼」「投稿済」の行は投稿しません。
- 画像は `images/` にあればそれを使い、無ければカード設定(JSON)から自動で作ります。
- I列のカード設定が「ポップ版」（`"style":"ポップ版"` と `slides` を持つJSON）のときは `make_pop.py` で作ります。
  - `"type":"image"` → 1080x1350 の画像（`images/<id>.jpg`）を通常投稿
  - `"type":"video"` → 読み上げ付き 1080x1920 の動画（`videos/<id>.mp4`）を**リール**として投稿（フィードにも表示）
  - 書式: `{"style":"ポップ版","id":"20_xxx","type":"video","slides":[{"tag":"…","title":"…<mark>強調</mark>","sub":"…","say":"読み上げ文","bg":"#fde3c7","svg":"<ouchi x=290 y=170 s=1.9 mood=happy/>"}]}`（詳しくは make_pop.py 冒頭）
- リール動画は `reel/` の仕組み（短尺・アニメーション・自然な声）で前もって作り `videos/` に置きます（詳しくは reel/README.md）。
- 投稿した記録は `posted.json` に残ります。
- 失敗すると GitHub からメールが届きます。

設定値（Settings → Secrets and variables → Actions）
- Variables（任意）: `SHEET_CSV_URL`, `IG_USER_ID`（未設定ならワークフロー内の既定値を使用）
- Secrets: `IG_TOKEN`（Instagramアクセストークン）, 任意で `GH_PAT`
