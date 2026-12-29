# Style-Bert-VITS2（JVNV, CC BY-SA 4.0）で各スライドの読み上げを作る
# 使い方: <python3.11環境>/bin/python reel/sbv_synth.py spec.json 出力フォルダ jvnv-M1-jp
# 声の初期値は2026年12月29日に社長が選んだ「落ち着いたナレーター風」（ゆっくり・少し低く・抑揚ひかえめ・「。」でひと呼吸）。
#   環境変数で変えられる: LENGTH(1.1) PITCH(0.96) INTON(0.85) SDP(0.1) NOISE(0.5) NOISEW(0.6) SPLIT(0.4) BREAK(1=「。」で間を取る)
import json, sys, subprocess, os
E = os.environ
from pathlib import Path
import numpy as np, soundfile as sf
from huggingface_hub import hf_hub_download
from style_bert_vits2.nlp import bert_models
from style_bert_vits2.constants import Languages
from style_bert_vits2.tts_model import TTSModel

spec, out, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
style = sys.argv[4] if len(sys.argv) > 4 else 'Neutral'
out.mkdir(parents=True, exist_ok=True)
BERT = 'ku-nlp/deberta-v2-large-japanese-char-wwm'
bert_models.load_model(Languages.JP, BERT); bert_models.load_tokenizer(Languages.JP, BERT)
repo = 'litagin/style_bert_vits2_jvnv'
files = {'jvnv-F1-jp': 'jvnv-F1-jp_e160_s14000.safetensors', 'jvnv-F2-jp': 'jvnv-F2_e166_s20000.safetensors', 'jvnv-M1-jp': 'jvnv-M1-jp_e158_s14000.safetensors'}
mp = hf_hub_download(repo, f'{name}/{files[name]}'); cp = hf_hub_download(repo, f'{name}/config.json'); sp = hf_hub_download(repo, f'{name}/style_vectors.npy')
model = TTSModel(model_path=mp, config_path=cp, style_vec_path=sp, device='cpu')
slides = json.loads(Path(spec).read_text())[0]['slides']
for i, s in enumerate(slides):
    text = s['say'].replace('。', '。\n').strip() if E.get('BREAK', '1') == '1' else s['say']
    sr, audio = model.infer(text=text, language=Languages.JP, style=style, style_weight=1.0, length=float(E.get('LENGTH', 1.1)), sdp_ratio=float(E.get('SDP', 0.1)), noise=float(E.get('NOISE', 0.5)), noise_w=float(E.get('NOISEW', 0.6)),
                            pitch_scale=float(E.get('PITCH', 0.96)), intonation_scale=float(E.get('INTON', 0.85)), line_split=True, split_interval=float(E.get('SPLIT', 0.4)))
    tmp = out / f'raw{i}.wav'; sf.write(tmp, audio, sr)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp), '-ac', '1', '-ar', '48000', str(out / f'slide_{i}.wav')], check=True)
    print(name, i, round(len(audio) / sr, 1), flush=True)
