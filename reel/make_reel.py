# ポップ版リール（短尺・アニメーション・自然な声）。make_pop.py の見た目を流用
# 使い方: VOICE_DIR=声のフォルダ python3 reel/make_reel.py spec.json 出力フォルダ
#   VOICE_DIR には sbv_synth.py が作る slide_0.wav, slide_1.wav ... を置く（未指定なら pyopenjtalk の声）
#   PREVIEW=1 で動画を作らず各スライドの静止画だけ出す（_work/p*.png）
import base64, json, os, re, subprocess, sys, math, wave
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import make_pop as mp
INK, TOM, PINK, CREAM, SUN = mp.INK, mp.TOM, mp.PINK, mp.CREAM, mp.SUN
FPS = 30; SR = 48000

def ouchi(x, y, s, mood='happy', body='#ffb347', roof=TOM):
    happy = 'M62 118 Q80 136 98 118'; worry = 'M64 126 Q80 114 96 126'
    closed = worry if mood == 'worry' else happy
    brow = f'<path d="M48 86 l18 -7 M112 86 l-18 -7" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' if mood == 'worry' else ''
    return (f'<g class="ouchi" transform="translate({x},{y}) scale({s})"><g class="bob" filter="url(#rough)">'
            f'<rect x="10" y="62" width="140" height="120" rx="22" fill="{body}" stroke="{INK}" stroke-width="8"/>'
            f'<path d="M-6 74 L80 0 L166 74" fill="{roof}" stroke="{INK}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<g class="eyes"><circle cx="56" cy="98" r="8" fill="{INK}"/><circle cx="104" cy="98" r="8" fill="{INK}"/></g>'
            f'<ellipse cx="36" cy="120" rx="11" ry="7" fill="{PINK}" opacity=".8"/><ellipse cx="124" cy="120" rx="11" ry="7" fill="{PINK}" opacity=".8"/>{brow}'
            f'<path class="m0" d="{closed}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
            f'<ellipse class="m1" cx="80" cy="124" rx="12" ry="10" fill="{INK}" style="display:none"/>'
            f'<rect x="62" y="140" width="36" height="42" rx="8" fill="{CREAM}" stroke="{INK}" stroke-width="6"/></g></g>')

def petal(x, y, r):
    return f'<g class="float" transform="translate({x},{y})"><g class="fl"><path transform="rotate({r})" d="M0 0 C12 -18 30 -10 22 6 C18 14 6 14 0 0Z" fill="{PINK}" stroke="{INK}" stroke-width="3"/></g></g>'

def expand(svg):
    at = lambda t: dict(re.findall(r'(\w+)=["\']?([^\s"\'/>]+)', t))
    svg = re.sub(r'<ouchi([^>]*)/>', lambda m: (lambda a: ouchi(a.get('x', 0), a.get('y', 0), a.get('s', 1), a.get('mood', 'happy'), a.get('body', '#ffb347'), a.get('roof', TOM)))(at(m.group(1))), svg)
    return re.sub(r'<petal([^>]*)/>', lambda m: (lambda a: petal(a.get('x', 0), a.get('y', 0), a.get('r', 0)))(at(m.group(1))), svg)

EXTRA_CSS = f"""#stage{{position:absolute;inset:0;transform-origin:50% 40%}}
mark{{background:linear-gradient({SUN},{SUN}) no-repeat left 88%;background-size:var(--m,0%) 45%}}
.pop,.ouchi .bob,.eyes,.fl{{transform-box:fill-box;transform-origin:50% 100%}}
.eyes,.fl{{transform-origin:50% 50%}}"""

JS = r"""
const cl=x=>Math.min(1,Math.max(0,x)), ease=x=>1-Math.pow(1-cl(x),3);
const back=x=>{x=cl(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const svg=document.querySelector('svg.ill');
[...svg.children].filter(e=>e.tagName!=='defs').forEach(e=>{const g=document.createElementNS('http://www.w3.org/2000/svg','g');g.setAttribute('class','pop');svg.insertBefore(g,e);g.appendChild(e)});
const pops=[...svg.querySelectorAll(':scope > g.pop')], ou=[...svg.querySelectorAll('.ouchi')], fl=[...svg.querySelectorAll('.fl')];
const $=s=>document.querySelector(s);
window.setT=(T,dur,talk,first)=>{const t=first?T+3:T/0.55;
  const st=$('#stage'); st.style.transform=`scale(${1+0.04*T/dur})`;
  const p=first?1:ease(t/0.4); const sh=$('.sheet');
  sh.style.transform=`rotate(-1.2deg) translateY(${(1-ease(t/0.45))*90}px)`; sh.style.opacity=first?1:cl(t/0.25);
  $('.tag').style.transform=`rotate(-4deg) scale(${back((t-0.15)/0.4)})`;
  const h=ease((t-0.25)/0.45); $('h1').style.transform=`translateY(${(1-h)*40}px)`; $('h1').style.opacity=h;
  document.querySelectorAll('mark').forEach(m=>m.style.setProperty('--m',(ease((t-0.65)/0.5)*100)+'%'));
  pops.forEach((g,i)=>{const s=back((t-0.45-0.13*i)/0.45); g.style.transform=`scale(${s})`; g.style.opacity=cl((t-0.45-0.13*i)/0.15)});
  ou.forEach((o,i)=>{const ph=i*0.37, sp=(i===0&&talk>0)?0.55:0.8;
    const b=Math.abs(Math.sin(Math.PI*(T/sp+ph))); const y=-b*(i===0&&talk>0?16:11);
    const sq=1-0.05*Math.pow(1-b,4);
    o.querySelector('.bob').style.transform=`translateY(${y}px) scale(${2-sq},${sq})`;
    const bl=((T+ph*3)%3.2)<0.13; o.querySelector('.eyes').style.transform=`scaleY(${bl?0.12:1})`;
    const tk=(i===0)?talk:0; o.querySelector('.m0').style.display=tk?'none':''; const m1=o.querySelector('.m1');
    m1.style.display=tk?'':'none'; m1.setAttribute('ry',tk===2?13:7);});
  fl.forEach((f,i)=>{const a=T*1.6+i*1.3; f.style.transform=`translate(${Math.sin(a)*10}px,${Math.cos(a*0.8)*12}px) rotate(${Math.sin(a*0.7)*25}deg)`});
  const bb=ease((t-0.55)/0.4); const bu=$('.bubble'); bu.style.transform=`translateY(${(1-bb)*60}px)`; bu.style.opacity=bb;
};"""

def voice(text):
    import pyopenjtalk
    x, sr = pyopenjtalk.tts(text, speed=1.0)
    if sr != SR:
        raise SystemExit(f'unexpected sr {sr}')
    return x.astype(np.float32)

def voice_file(d, i):
    w = wave.open(str(Path(d) / f'slide_{i}.wav')); assert w.getframerate() == SR
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    nz = np.where(np.abs(x) > 0.01)[0]; return x[max(0, nz[0] - 480):nz[-1] + 2400] if len(nz) else x

def bgm(sec):
    # やわらかいオルゴール風の伴奏（C-G-Am-F, 1コード2秒）
    t = np.arange(int(sec * SR)) / SR; out = np.zeros_like(t)
    chords = [[60, 64, 67, 72], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]]
    f = lambda n: 440 * 2 ** ((n - 69) / 12)
    step = 0.25
    for k in range(int(sec / step)):
        ch = chords[int(k * step / 2) % 4]; n = ch[[0, 2, 1, 3, 2, 1, 3, 2][k % 8]] + 12
        s0 = int(k * step * SR); L = min(int(1.6 * SR), len(t) - s0)
        if L <= 0: break
        tt = np.arange(L) / SR; env = np.exp(-tt * 3.2) * (1 - np.exp(-tt * 200))
        out[s0:s0 + L] += env * (np.sin(2 * np.pi * f(n) * tt) + 0.3 * np.sin(4 * np.pi * f(n) * tt)) * 0.18
    for k in range(int(sec / 2) + 1):  # ベース
        n = chords[k % 4][0] - 12; s0 = int(k * 2 * SR); L = min(int(2 * SR), len(t) - s0)
        if L <= 0: break
        tt = np.arange(L) / SR; out[s0:s0 + L] += np.exp(-tt * 1.2) * np.sin(2 * np.pi * f(n) * tt) * 0.22
    fade = np.minimum(1, np.minimum(t / 1.0, (sec - t) / 2.0)); return (out * fade).astype(np.float32)

def main(spec, outdir):
    out = Path(outdir).resolve(); work = out / '_work'; work.mkdir(parents=True, exist_ok=True)
    links = mp.ensure_fonts(); logo = base64.b64encode((Path(mp.__file__).parent / 'assetbox_logo.png').read_bytes()).decode()
    it = json.loads(Path(spec).read_text())[0]; slides = it['slides']
    # 音声：スライドごとに合成し、前後の間を短めにしてつなぐ
    LEAD, TAIL = float(os.environ.get('LEAD',0.12)), float(os.environ.get('TAIL',0.2))
    segs, durs, talks = [], [], []
    for i, s in enumerate(slides):
        v = voice_file(os.environ['VOICE_DIR'], i) if os.environ.get('VOICE_DIR') else voice(s['say']); v = v / (np.abs(v).max() + 1e-9) * 0.9
        tail = 1.4 if i == len(slides) - 1 else TAIL
        seg = np.concatenate([np.zeros(int(SR * (0.05 if i == 0 else LEAD)), np.float32), v, np.zeros(int(SR * tail), np.float32)])
        n = math.ceil(len(seg) / SR * FPS); seg = np.pad(seg, (0, n * SR // FPS - len(seg)) if n * SR // FPS > len(seg) else (0, 0))
        segs.append(seg); durs.append(n / FPS)
        hop = SR // FPS; env = np.array([np.sqrt(np.mean(seg[k * hop:(k + 1) * hop] ** 2)) for k in range(n)])
        th = env.max() * 0.12; tk = np.where(env > th * 3, 2, np.where(env > th, 1, 0))
        tk = np.maximum(tk, np.roll(tk, 1)); talks.append(tk.tolist())
    speech = np.concatenate(segs); total = len(speech) / SR
    def wr(path, x):
        w = wave.open(str(path), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    wr(work / 'voice.wav', speech); wr(work / 'bgm.wav', bgm(total))
    lst = work / 'list.txt'
    with sync_playwright() as p, open(lst, 'w') as L:
        b = p.chromium.launch(args=['--allow-file-access-from-files'])
        for i, s in enumerate(slides):
            pg = b.new_page(viewport={'width': 1080, 'height': 1920})
            h = (f"<!doctype html><html><head><meta charset=utf-8>{links}<style>{mp.css(1920)}{EXTRA_CSS}</style></head>"
                 f"<body style='--bg:{s.get('bg', '#fde3c7')}'><div id=stage><div class=sheet><div class=tape></div><div class=tag>{s['tag']}</div><h1>{s['title']}</h1>"
                 f"<svg class=ill viewBox='0 0 880 640'>{mp.DEFS}{expand(s.get('svg', ''))}</svg></div><div class=bubble>{s.get('sub', '')}</div>"
                 f"<div class=foot><img src='data:image/png;base64,{logo}'>アセットボックス</div></div><script>{JS}</script></body></html>")
            hp = work / f'{i}.html'; hp.write_text(h); pg.goto(hp.as_uri()); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(400)
            if os.environ.get('PREVIEW'):
                for tt,tk in [(0.3,0),(0.7,1),(2.0,2)]:
                    pg.evaluate('([t,d,tk,f])=>setT(t,d,tk,f)', [tt, durs[i], tk, i == 0]); pg.screenshot(path=str(work/f'p{i}_{tt}.png'))
                pg.close(); continue
            n = len(talks[i]); last = i == len(slides) - 1
            vf = 'format=yuv420p' + (f',fade=t=out:st={durs[i] - 0.8:.3f}:d=0.8' if last else '')
            tmp = work / f't{i}.mp4'; fin = work / f'v{i}.mp4'
            ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                                   '-vf', vf, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), str(tmp)], stdin=subprocess.PIPE)
            for k in range(n):
                pg.evaluate('([t,d,tk,f])=>setT(t,d,tk,f)', [k / FPS, durs[i], talks[i][k], i == 0])
                ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
            ff.stdin.close()
            if ff.wait() != 0: raise SystemExit('ffmpeg failed')
            os.replace(tmp, fin); L.write(f"file '{fin}'\n"); pg.close(); print('scene', i, f'{durs[i]:.1f}s', flush=True)
        b.close()
    if os.environ.get('PREVIEW'): return
    silent = work / 'silent.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(silent)], check=True)
    af = ('[1:a]highpass=f=70,lowpass=f=10000,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,volume=1.0,asplit[v][vs];'
          '[2:a]volume=0.22[m];[m][vs]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];'
          '[v][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]')
    tmp = out / f"{it['id']}.tmp.mp4"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(silent), '-i', str(work / 'voice.wav'), '-i', str(work / 'bgm.wav'),
                    '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', str(tmp)], check=True)
    os.replace(tmp, out / f"{it['id']}.mp4"); print('ok', it['id'] + '.mp4', round(total, 1), '秒')

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
