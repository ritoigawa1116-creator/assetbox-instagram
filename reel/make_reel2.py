# ポップ版リール 第2版：動きを増やした版（2026年12月29日に社長が承認。今後のリールはこちらで作る）
#  ・上に動画のテーマ見出しを固定表示  ・ステップ（ひとつめ〜）のタブで今どこかを表示
#  ・イラストは最初うすく置いておき、読み上げに合わせて1つずつ現れる
#  ・読み上げに合わせた大きな字幕（テロップ）  ・吹き出しの文はカード下の帯で後から出る
# 使い方: VOICE_DIR=声のフォルダ python3 reel/make_reel2.py spec.json 出力フォルダ（PREVIEW=1 で各スライドの静止画だけ _work/p*.png に出す）
#   スライドに "telop":"字幕1|字幕2|…" があればそれを字幕に使う（無ければ say を句読点で区切る）
#   動画に "head":"見出し" があれば上の固定見出しに使う（無ければ1枚目の tag と title）
import base64, json, os, re, subprocess, sys, math, wave
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / 'reel'))
import make_pop as mp
import make_reel as r1
INK, TOM, PINK, CREAM, SUN = mp.INK, mp.TOM, mp.PINK, mp.CREAM, mp.SUN
GREEN = '#3f9a6b'
FPS, SR = r1.FPS, r1.SR
STEPS = ['ひとつめ', 'ふたつめ', 'みっつめ', 'よっつめ', 'いつつめ']
plain = lambda h: re.sub(r'<[^>]+>', '', h.replace('<br>', ' ')).strip()

CSS = f"""*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;font-family:'Zen Maru Gothic',sans-serif;color:{INK};overflow:hidden;position:relative;background-color:var(--bg);background-image:radial-gradient(rgba(74,50,34,.10) 2.5px,transparent 3px);background-size:34px 34px}}
#stage{{position:absolute;inset:0;transform-origin:50% 45%}}
.head{{position:absolute;left:0;right:0;top:0;height:250px;background:{CREAM};border-bottom:6px solid {INK};padding:92px 60px 0;display:flex;flex-direction:column;align-items:center}}
.head .hl{{display:flex;align-items:center;gap:14px;font-size:30px;font-weight:700}}
.head .hl img{{width:54px;mix-blend-mode:multiply}}
.head .hl span{{background:{INK};color:{CREAM};border-radius:10px;padding:2px 14px}}
.head .ht{{margin-top:14px;font-weight:900;text-align:center;line-height:1.25;white-space:nowrap}}
.head .ht b{{color:{TOM}}}
.tabs{{position:absolute;left:60px;right:60px;top:280px;height:76px;display:flex;gap:16px}}
.tab{{flex:1;border-radius:38px;border:5px solid {INK};background:#fff;opacity:.35;display:flex;align-items:center;justify-content:center;gap:10px;font-size:34px;font-weight:900;transform-origin:50% 50%}}
.tab i{{font-style:normal;width:46px;height:46px;border-radius:50%;background:{INK};color:#fff;display:flex;align-items:center;justify-content:center;font-size:30px}}
.tab.done{{opacity:1;background:{GREEN};color:#fff}} .tab.done i{{background:#fff;color:{GREEN}}}
.tab.now{{opacity:1;background:{TOM};color:#fff}} .tab.now i{{background:#fff;color:{TOM}}}
.sheet{{position:absolute;left:56px;right:56px;top:390px;height:1000px;background:{CREAM};border:6px solid {INK};border-radius:46px;box-shadow:12px 14px 0 {INK}}}
.notabs .sheet{{top:300px;height:1090px}}
.tag{{position:absolute;top:34px;left:56px;font-family:'Yusei Magic';font-size:50px;color:{TOM};transform-origin:0 50%}}
h1{{position:absolute;top:104px;left:56px;right:40px;font-weight:900;font-size:82px;line-height:1.3}}
h1 .ln{{display:block}}
mark{{color:{INK};padding:0 4px;background:linear-gradient({SUN},{SUN}) no-repeat left 88%;background-size:var(--m,0%) 45%}}
.ill{{position:absolute;left:50%;margin-left:-410px;width:820px;height:522px;top:310px}}
.notabs .ill{{top:325px;margin-left:-450px;width:900px;height:573px}}
.band{{position:absolute;left:30px;right:30px;bottom:28px;height:140px;border-radius:30px;background:{INK};color:{CREAM};display:flex;align-items:center;justify-content:center;text-align:center;font-size:46px;font-weight:900;line-height:1.45;padding:0 20px}}
.band.ghost{{background:#d9cfc4;color:#f4eee6}}
.telop{{position:absolute;left:30px;right:30px;top:1420px;height:150px;display:flex;align-items:center;justify-content:center}}
.telop div{{font-weight:900;color:#fff;-webkit-text-stroke:14px {INK};paint-order:stroke fill;white-space:nowrap;transform-origin:50% 60%;text-shadow:0 8px 0 {INK}}}
.pop,.ouchi .bob,.eyes,.fl{{transform-box:fill-box;transform-origin:50% 100%}}
.eyes,.fl{{transform-origin:50% 50%}}"""

JS = r"""
const cl=x=>Math.min(1,Math.max(0,x)), ease=x=>1-Math.pow(1-cl(x),3);
const back=x=>{x=cl(x);const c=2.2;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const svg=document.querySelector('svg.ill');
[...svg.children].filter(e=>e.tagName!=='defs').forEach(e=>{const g=document.createElementNS('http://www.w3.org/2000/svg','g');g.setAttribute('class','pop');svg.insertBefore(g,e);g.appendChild(e)});
const allp=[...svg.querySelectorAll(':scope > g.pop')];
const isFl=g=>g.querySelector('.float'), isOu=g=>g.querySelector('.ouchi');
const pops=[...allp.filter(isOu),...allp.filter(g=>!isOu(g)&&!isFl(g))], fls=allp.filter(isFl);
const ou=[...svg.querySelectorAll('.ouchi')], fl=[...svg.querySelectorAll('.fl')];
const $=s=>document.querySelector(s);
window.setT=(T,dur,talk,first,cap,capT,cuts)=>{
  const st=$('#stage'); st.style.transform=`scale(${1+0.035*T/dur})`;
  const sh=$('.sheet');
  if(first){sh.style.transform='none';sh.style.opacity=1}
  else{const e=ease(T/0.35); sh.style.transform=`translateX(${(1-e)*1100}px) rotate(${(1-e)*4}deg)`;}
  const tg=$('.tag'); tg.style.transform=`scale(${first?1:back((T-0.2)/0.35)})`;
  document.querySelectorAll('h1 .ln').forEach((l,i)=>{const h=first?1:ease((T-0.25-0.18*i)/0.3); l.style.opacity=h; l.style.transform=`translateY(${(1-h)*30}px)`});
  document.querySelectorAll('mark').forEach(m=>m.style.setProperty('--m',(first?ease((T-0.1)/0.5):ease((T-0.65)/0.45))*100+'%'));
  // イラスト：うすく置いておき、順番に現れる
  pops.forEach((g,i)=>{const t0=cuts[i]; if(first){g.style.opacity=1;g.style.transform='scale(1)';return}
    const k=(T-t0)/0.4; if(k<0){g.style.opacity=0.16;g.style.transform='scale(1)';}
    else{g.style.opacity=0.16+0.84*cl(k*3); const s=k<1?(0.6+0.4*back(k)):1; g.style.transform=`scale(${s})`}});
  fls.forEach(g=>{g.style.opacity=cl(T/0.3)});
  ou.forEach((o,i)=>{const ph=i*0.37, sp=(i===0&&talk>0)?0.5:0.8;
    const b=Math.abs(Math.sin(Math.PI*(T/sp+ph))); const y=-b*(i===0&&talk>0?18:11);
    const sq=1-0.06*Math.pow(1-b,4);
    o.querySelector('.bob').style.transform=`translateY(${y}px) scale(${2-sq},${sq})`;
    const bl=((T+ph*3)%3.2)<0.13; o.querySelector('.eyes').style.transform=`scaleY(${bl?0.12:1})`;
    const tk=(i===0)?talk:0; o.querySelector('.m0').style.display=tk?'none':''; const m1=o.querySelector('.m1');
    m1.style.display=tk?'':'none'; m1.setAttribute('ry',tk===2?13:7);});
  fl.forEach((f,i)=>{const a=T*1.8+i*1.3; f.style.transform=`translate(${Math.sin(a)*12}px,${Math.cos(a*0.8)*14}px) rotate(${Math.sin(a*0.7)*30}deg)`});
  // 下の帯：あとから点灯
  const bd=$('.band'), bt=cuts[cuts.length-1]; const on=first?T>0.6:T>bt;
  bd.classList.toggle('ghost',!on); const kb=(T-(first?0.6:bt))/0.35; bd.style.transform=`scale(${on&&kb<1?0.9+0.1*back(kb):1})`;
  // ステップのタブ
  const nt=$('.tab.now'); if(nt){nt.style.transform=`scale(${back((T-0.1)/0.4)})`}
  // 字幕
  const tl=$('.telop div'); tl.textContent=cap; const n=[...cap].length; tl.style.fontSize=Math.min(84,980/Math.max(n,1))+'px';
  const kc=(T-capT)/0.22; tl.style.transform=`scale(${kc<1?0.75+0.25*back(kc):1})`; tl.style.opacity=cap?1:0;
};"""

def telop_chunks(s):
    if s.get('telop'): return [c for c in s['telop'].split('|') if c]
    parts = [p for p in re.findall(r'[^、。？！?!]+[、。？！?!]*', s['say']) if p.strip()]
    out = []
    for p in parts:
        if out and len(re.sub(r'[、。]', '', out[-1])) < 4: out[-1] += p
        else: out.append(p)
    return [re.sub(r'[、。]$', '', c) for c in out]

def cap_times(env, chunks, fps):
    # 声の区切り（無音）を探して字幕を切り替える。うまく見つからなければ文字数で割る
    th = env.max() * 0.1; v = env > th; idx = np.where(v)[0]
    if len(idx) == 0: return [0.0] * len(chunks)
    a, b = idx[0], idx[-1]; gaps = []; k = a
    while k <= b:
        if not v[k]:
            j = k
            while j <= b and not v[j]: j += 1
            if j - k >= 3: gaps.append(((k + j) / 2, j - k))
            k = j
        else: k += 1
    need = len(chunks) - 1
    w = np.array([len(c) for c in chunks], float); prop = a + (b - a) * np.cumsum(w)[:-1] / w.sum()
    if need == 0: return [a / fps]
    if len(gaps) >= need:
        cand = sorted(gaps, key=lambda g: -g[1])[:max(need * 2, need)]
        # 文字数で予想した位置にいちばん近い区切りを順番に選ぶ
        pts = sorted(c[0] for c in cand); sel = []
        for p in prop:
            best = min((q for q in pts if q not in sel and (not sel or q > sel[-1])), key=lambda q: abs(q - p), default=p)
            sel.append(best)
        cuts = sel
    else: cuts = list(prop)
    return [a / fps] + [c / fps for c in cuts]

def main(spec, outdir):
    out = Path(outdir).resolve(); work = out / '_work'; work.mkdir(parents=True, exist_ok=True)
    links = mp.ensure_fonts(); logo = base64.b64encode((REPO / 'assetbox_logo.png').read_bytes()).decode()
    it = json.loads(Path(spec).read_text())[0]; slides = it['slides']
    head = it.get('head') or (slides[0]['tag'] + '｜' + re.sub(r'</?mark>', '', slides[0]['title']).replace('<br>', ' '))
    if '｜' in head:
        a, b2 = head.split('｜', 1); head_html = f"<span style='color:{TOM}'>{a}</span>　{b2}"; hl = len(a) + 1 + len(b2)
    else: head_html = head; hl = len(head)
    head_html = f"<div class=ht style='font-size:{min(54, int(930 / max(hl, 1)))}px'>{head_html}</div>"
    steps = [(i, re.search(r'<mark>(.*?)</mark>', s['title'])) for i, s in enumerate(slides) if s['tag'] in STEPS]
    steps = [(i, plain(m.group(1)) if m else plain(slides[i]['title'])) for i, m in steps]
    LEAD, TAIL = float(os.environ.get('LEAD', 0.12)), float(os.environ.get('TAIL', 0.25))
    segs, durs, talks, envs = [], [], [], []
    for i, s in enumerate(slides):
        v = r1.voice_file(os.environ['VOICE_DIR'], i) if os.environ.get('VOICE_DIR') else r1.voice(s['say']); v = v / (np.abs(v).max() + 1e-9) * 0.9
        tail = 1.4 if i == len(slides) - 1 else TAIL
        seg = np.concatenate([np.zeros(int(SR * (0.05 if i == 0 else LEAD)), np.float32), v, np.zeros(int(SR * tail), np.float32)])
        n = math.ceil(len(seg) / SR * FPS); seg = np.pad(seg, (0, max(0, n * SR // FPS - len(seg))))
        segs.append(seg); durs.append(n / FPS)
        hop = SR // FPS; env = np.array([np.sqrt(np.mean(seg[k * hop:(k + 1) * hop] ** 2)) for k in range(n)])
        th = env.max() * 0.12; tk = np.where(env > th * 3, 2, np.where(env > th, 1, 0))
        tk = np.maximum(tk, np.roll(tk, 1)); talks.append(tk.tolist()); envs.append(env)
    speech = np.concatenate(segs); total = len(speech) / SR
    r1_wr = lambda path, x: (lambda w: (w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR), w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()), w.close()))(wave.open(str(path), 'wb'))
    r1_wr(work / 'voice.wav', speech); r1_wr(work / 'bgm.wav', r1.bgm(total))
    lst = work / 'list.txt'
    with sync_playwright() as p, open(lst, 'w') as L:
        b = p.chromium.launch(args=['--allow-file-access-from-files'])
        for i, s in enumerate(slides):
            chunks = telop_chunks(s); ct = cap_times(envs[i], chunks, FPS)
            si = [k for k, (j, _) in enumerate(steps) if j == i]
            tabs = ''
            if si:
                tabs = '<div class=tabs>' + ''.join(f"<div class='tab {'now' if k == si[0] else 'done' if k < si[0] else ''}'><i>{k + 1}</i>{lab}</div>" for k, (_, lab) in enumerate(steps)) + '</div>'
            lines = ''.join(f"<span class=ln>{l}</span>" for l in s['title'].split('<br>'))
            body_cls = '' if si else 'notabs'
            h = (f"<!doctype html><html><head><meta charset=utf-8>{links}<style>{CSS}</style></head>"
                 f"<body class='{body_cls}' style='--bg:{s.get('bg', '#fde3c7')}'><div id=stage>"
                 f"<div class=head><div class=hl><img src='data:image/png;base64,{logo}'>アセットボックス<span>空き家・相続の相談窓口</span></div>{head_html}</div>{tabs}"
                 f"<div class=sheet><div class=tag>{s['tag']}</div><h1>{lines}</h1>"
                 f"<svg class=ill viewBox='0 50 880 560'>{mp.DEFS}{r1.expand(s.get('svg', ''))}</svg><div class=band>{s.get('sub', '')}</div></div>"
                 f"<div class=telop><div></div></div></div><script>{JS}</script></body></html>")
            hp = work / f'{i}.html'; hp.write_text(h); pg = b.new_page(viewport={'width': 1080, 'height': 1920})
            pg.goto(hp.as_uri()); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(400)
            npop = pg.evaluate("document.querySelectorAll('svg.ill > g.pop').length - [...document.querySelectorAll('svg.ill > g.pop')].filter(g=>g.querySelector('.float')).length")
            d = durs[i]; t0, t1 = 0.45, max(0.9, min(d * 0.62, 0.45 + 0.55 * npop))
            cuts = [t0 + (t1 - t0) * k / max(1, npop) for k in range(npop)] + [min(d * 0.7, t1 + 0.4)]
            def frame(T, tk):
                c = 0
                for k, tt in enumerate(ct):
                    if T >= tt - 0.05: c = k
                pg.evaluate('([t,d,tk,f,cap,ctT,cuts])=>setT(t,d,tk,f,cap,ctT,cuts)', [T, d, tk, i == 0, chunks[c], ct[c] - 0.05, cuts])
            if os.environ.get('PREVIEW'):
                for tt in [0.15, d * 0.35, d * 0.9]:
                    frame(tt, 1); pg.screenshot(path=str(work / f'p{i}_{tt:.1f}.png'))
                pg.close(); continue
            n = len(talks[i]); last = i == len(slides) - 1
            vf = 'format=yuv420p' + (f',fade=t=out:st={d - 0.8:.3f}:d=0.8' if last else '')
            tmp = work / f't{i}.mp4'; fin = work / f'v{i}.mp4'
            ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                                   '-vf', vf, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), str(tmp)], stdin=subprocess.PIPE)
            for k in range(n):
                frame(k / FPS, talks[i][k]); ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
            ff.stdin.close()
            if ff.wait() != 0: raise SystemExit('ffmpeg failed')
            os.replace(tmp, fin); L.write(f"file '{fin}'\n"); pg.close(); print('scene', i, f'{d:.1f}s', chunks, [round(x, 2) for x in ct], flush=True)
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
