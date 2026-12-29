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
- Style-Bert-VITS2 の JVNV モデル **jvnv-M1-jp（男性）**。2026年12月29日から、落ち着いたナレーター風の設定（ゆっくり・少し低く・抑揚ひかえめ・「。」でひと呼吸）が sbv_synth.py の初期値。`LENGTH=` などは付けずに実行する。
- ライセンス CC BY-SA 4.0。**キャプションの最後に次の1行を入れる**：
  `音声：Style-Bert-VITS2 JVNVモデル（CC BY-SA 4.0）`

## 手順
```bash
# 1) 音声合成の環境（Python 3.11 が必要。約6GB）
pip install --break-system-packages uv
uv venv -p 3.11 sbv
VIRTUAL_ENV=$PWD/sbv uv pip install style-bert-vits2==2.5.0 soundfile "setuptools<81" "numpy<2" "transformers==4.44.2"
# 2) 読み上げ（huggingface.co と *.hf.co への接続が必要）
sbv/bin/python reel/sbv_synth.py reel/specs/<id>.json voices/<id> jvnv-M1-jp
# 3) 動画（playwright, ffmpeg, numpy, pillow が必要）
PREVIEW=1 VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel.py reel/specs/<id>.json out   # 静止画で確認
VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel.py reel/specs/<id>.json out
cp out/<id>.mp4 videos/<id>.mp4
```
`sbv/`・`voices/`・`out/` はリポジトリに入れない。

## 2026年12月29日からの変更（社長の承認済み）
- **投稿は週4本すべてリール動画**（月・水・金・土）。静止画は作らない。
- 動画は **`reel/make_reel2.py`**（動きを増やした第2版）で作る。`make_reel.py` は旧版として残す。
  - 上にテーマの見出しを固定表示／ステップ（ひとつめ〜）のタブで今どこかを表示
  - イラストは最初うすく置き、読み上げに合わせて1つずつ現れる（1枚に3〜6個のパーツで描くと、次々に出てにぎやかになる）
  - 読み上げに合わせた大きな字幕。スライドに `"telop":"字幕1|字幕2"` を書けば字幕の文を指定できる（読み上げを かな で書いた語は、字幕では漢字にしたいときに使う）
  - 吹き出しの文（sub）はカード下の帯に出て、説明が進むと点灯する
  - 1枚目は最初のフレームから全部表示（つかみ）
```bash
PREVIEW=1 VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel2.py reel/specs/<id>.json out   # _work/p*.png で確認
VOICE_DIR=$PWD/voices/<id> python3 reel/make_reel2.py reel/specs/<id>.json out
```
- 音声合成の環境で `torch.jit` のエラーが出るときは `VIRTUAL_ENV=$PWD/sbv uv pip install "torch==2.8.0"` で直る。
- 声を落ち着いた設定にしたぶん読み上げが長くなるので、読み上げ（say）は全体で **約120字以内** を目安にする（動画20〜30秒、長くても35秒）。
