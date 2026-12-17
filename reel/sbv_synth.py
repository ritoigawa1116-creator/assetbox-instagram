# Style-Bert-VITS2（JVNV, CC BY-SA 4.0）で各スライドの読み上げを作る
# 使い方: <python3.11環境>/bin/python reel/sbv_synth.py spec.json 出力フォルダ jvnv-M1-jp   （LENGTH=0.92 で少し速く）
import json, sys, subprocess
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
    sr, audio = model.infer(text=s['say'], language=Languages.JP, style=style, style_weight=1.0, length=float(__import__('os').environ.get('LENGTH',1.0)), sdp_ratio=0.2, noise=0.6, noise_w=0.8, line_split=True, split_interval=0.35)
    tmp = out / f'raw{i}.wav'; sf.write(tmp, audio, sr)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp), '-ac', '1', '-ar', '48000', str(out / f'slide_{i}.wav')], check=True)
    print(name, i, round(len(audio) / sr, 1), flush=True)
