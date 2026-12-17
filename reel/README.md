# リール動画の作り方（短尺・アニメーション・自然な声）

2026年12月から、リール（カード設定の `"type":"video"`）はこのフォルダの仕組みで**前もって**作り、`videos/<id>.mp4` としてリポジトリに置く。
`post.py` は `videos/` に動画があればそれをそのまま投稿する（無い場合だけ従来の `make_pop.py` で作る）。

## 動画のルール
- 長さは **20〜30秒**（長くても35秒）。
- **最初の1〜2秒で結論・つかみ**を見せる。1枚目は最初のフレームから全部表示され、読み上げもすぐ始まる（make_reel.py が自動で行う）。
- 1枚あたり **4〜7秒** で切り替える。スライドは5枚前後。
- 読み上げ（say）は全体で **約140字以内**。「ひとつめ。〜を確認。」のように短く言い切る。詳しい説明はキャプションに任せる。
- 電話番号は読み上げず、最後のスライドに表示するだけ。
- テーマ・事実・見出しの内容はカード設定から変えない。短くするのは言い回しだけ。
- 短くした台本は `reel/specs/<id>.json` に保存する（投稿管理表のカード設定は触らない）。

## 声
- Style-Bert-VITS2 の JVNV モデル **jvnv-M1-jp（男性）**、`LENGTH=0.92`。
- ライセンス CC BY-SA 4.0。**キャプションの最後に次の1行を入れる**：
  `音声：Style-Bert-VITS2 JVNVモデル（CC BY-SA 4.0）`

## 手順
```bash
# 1) 音声合成の環境（Python 3.11 が必要。約6GB）
pip install --break-system-packages uv
uv venv -p 3.11 sbv
VIRTUAL_ENV=$PWD/sbv uv pip install style-bert-vits2==2.5.0 soundfile "setuptools<81" "numpy<2" "transformers==4.44.2"
# 2) 読み上げ（huggingface.co と *.hf.co への接続が必要）
LENGTH=0.92 sbv/bin/python reel/sbv_synth.py reel/specs/<id>.json voices/<id> jvnv-M1-jp
# 3) 動画（playwright, ffmpeg, numpy, pillow が必要）
PREVIEW=1 VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel.py reel/specs/<id>.json out   # 静止画で確認
VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel.py reel/specs/<id>.json out
cp out/<id>.mp4 videos/<id>.mp4
```
`sbv/`・`voices/`・`out/` はリポジトリに入れない。
