# アセットボックス ポップ版（手描き風・おうちくん）画像／スライド動画 生成
# 使い方: python3 make_pop.py spec.json 出力フォルダ   ※同じフォルダに assetbox_logo.png を置く
# 必要: playwright(chromium), ffmpeg, pyopenjtalk, numpy, pillow, npm(フォント取得用)
# spec.json: [{"id":"08_xxx","type":"video" または "image",
#   "slides":[{"tag":"ポイント①","title":"見出し<br><mark>強調</mark>","sub":"字幕/本文(<br>可)","say":"読み上げ文(videoのみ)",
#              "bg":"#fde3c7","svg":"viewBox 0 0 880 640 のSVG要素。<ouchi x=110 y=200 s=1.9 mood=happy/> と <petal x= y= r=/> が使える"}]}]
# 色: INK #4a3222 / TOM #e8613c / LEAF #3f9a6b / SUN #ffd23f / SKY #7cc4e8 / PINK #f6a5b8 / CREAM #fffaf0
# フォント: Zen Maru Gothic(本文), Yusei Magic(手書き), Dela Gothic One(強調)。手描き感は filter="url(#rough)"
# video → 1080x1920 リール用 mp4（各スライド=読み上げの長さ）。image → 1080x1350 の jpg（slides[0] を使用）
import base64, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np, wave
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
INK='#4a3222'; TOM='#e8613c'; LEAF='#3f9a6b'; SUN='#ffd23f'; SKY='#7cc4e8'; PINK='#f6a5b8'; CREAM='#fffaf0'
FONTS={'zen-maru-gothic':['700','900'],'yusei-magic':['400'],'dela-gothic-one':['400']}
def ensure_fonts():
    fd=HERE/'fonts'; fd.mkdir(exist_ok=True); css=[]
    for name,ws in FONTS.items():
        pk=fd/name/'package'
        if not pk.exists():
            subprocess.run(['npm','pack',f'@fontsource/{name}','--silent','--pack-destination',str(fd)],check=True,capture_output=True)
            tgz=sorted(fd.glob(f'fontsource-{name}-*.tgz'))[-1]; (fd/name).mkdir(exist_ok=True)
            subprocess.run(['tar','xzf',str(tgz),'-C',str(fd/name)],check=True)
        css+= [f'<link rel=stylesheet href="file://{pk}/{w}.css">' for w in ws]
    return ''.join(css)
def ouchi(x,y,s,mood='happy',body='#ffb347',roof=TOM):
    mouth={'happy':'M62 118 Q80 136 98 118','worry':'M64 126 Q80 114 96 126'}.get(mood,'')
    m=f'<path d="{mouth}" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>' if mouth else f'<ellipse cx="80" cy="122" rx="9" ry="11" fill="{INK}"/>'
    brow=f'<path d="M46 80 l20 6 M114 80 l-20 6" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' if mood=='worry' else ''
    return f'''<g transform="translate({x},{y}) scale({s})" filter="url(#rough)"><rect x="10" y="62" width="140" height="120" rx="22" fill="{body}" stroke="{INK}" stroke-width="8"/><path d="M-6 74 L80 0 L166 74" fill="{roof}" stroke="{INK}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"/><circle cx="56" cy="98" r="8" fill="{INK}"/><circle cx="104" cy="98" r="8" fill="{INK}"/><ellipse cx="36" cy="120" rx="11" ry="7" fill="{PINK}" opacity=".8"/><ellipse cx="124" cy="120" rx="11" ry="7" fill="{PINK}" opacity=".8"/>{brow}{m}<rect x="62" y="140" width="36" height="42" rx="8" fill="{CREAM}" stroke="{INK}" stroke-width="6"/></g>'''
def petal(x,y,r): return f'<path transform="translate({x},{y}) rotate({r})" d="M0 0 C12 -18 30 -10 22 6 C18 14 6 14 0 0Z" fill="{PINK}" stroke="{INK}" stroke-width="3"/>'
def expand(svg):
    at=lambda t: dict(re.findall(r'(\w+)=["\']?([^\s"\'/>]+)',t))
    svg=re.sub(r'<ouchi([^>]*)/>',lambda m:(lambda a:ouchi(a.get('x',0),a.get('y',0),a.get('s',1),a.get('mood','happy'),a.get('body','#ffb347'),a.get('roof',TOM)))(at(m.group(1))),svg)
    return re.sub(r'<petal([^>]*)/>',lambda m:(lambda a:petal(a.get('x',0),a.get('y',0),a.get('r',0)))(at(m.group(1))),svg)
DEFS='<defs><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="6"/></filter></defs>'
def css(h):
    v=h==1920
    sheet_h=1310 if v else 1000; ill_top=440 if v else 380; ill_h=691 if v else 560
    bub = f".bubble{{position:absolute;left:70px;right:70px;top:1490px;min-height:250px}}" if v else f".bubble{{position:absolute;left:90px;right:90px;top:1050px;min-height:160px;font-size:44px!important}}"
    return f"""*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:{h}px;font-family:'Zen Maru Gothic',sans-serif;color:{INK};overflow:hidden;position:relative;background-color:var(--bg);background-image:radial-gradient(rgba(74,50,34,.10) 2.5px,transparent 3px);background-size:34px 34px}}
.sheet{{position:absolute;left:60px;right:60px;top:{110 if v else 70}px;height:{sheet_h}px;background:{CREAM};border:6px solid {INK};border-radius:46px;box-shadow:14px 16px 0 {INK};transform:rotate(-1.2deg)}}
.tape{{position:absolute;top:-30px;left:50%;width:240px;height:64px;margin-left:-120px;background:rgba(255,210,63,.85);transform:rotate(3deg)}}
.tag{{position:absolute;top:70px;left:70px;font-family:'Yusei Magic';font-size:54px;color:{TOM};transform:rotate(-4deg)}}
h1{{position:absolute;top:160px;left:70px;right:50px;font-weight:900;font-size:{84 if v else 78}px;line-height:1.35}}
mark{{background:linear-gradient(transparent 55%,{SUN} 55%);color:{INK};padding:0 4px}}
.ill{{position:absolute;left:{0 if v else 100}px;top:{ill_top}px;width:{950 if v else 770}px;height:{ill_h}px}}
.bubble{{background:#fff;border:6px solid {INK};border-radius:40px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:50px;font-weight:700;line-height:1.6;padding:26px}}
{bub}
.bubble:before{{content:'';position:absolute;top:-46px;left:140px;border:22px solid transparent;border-bottom:24px solid {INK}}}
.foot{{position:absolute;bottom:{40 if v else 12}px;right:70px;display:flex;align-items:center;gap:14px;font-size:30px;font-weight:700}}
.foot img{{width:64px;mix-blend-mode:multiply}}"""
def tts(texts,path):
    import pyopenjtalk
    allw=[];durs=[];sr=48000
    for t in texts:
        x,sr=pyopenjtalk.tts(t,speed=1.05)
        x=np.concatenate([np.zeros(int(sr*.25)),x,np.zeros(int(sr*.6))]).astype(np.int16); allw.append(x); durs.append(len(x)/sr)
    w=wave.open(str(path),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.concatenate(allw).tobytes());w.close()
    return durs
def main(spec,out):
    out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True); work=out/'_work'; work.mkdir(exist_ok=True)
    links=ensure_fonts(); logo=base64.b64encode((HERE/'assetbox_logo.png').read_bytes()).decode()
    items=json.loads(Path(spec).read_text())
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--allow-file-access-from-files'])
        for it in items:
            vid=it.get('type')=='video'; H=1920 if vid else 1350
            pg=b.new_page(viewport={'width':1080,'height':H}); pngs=[]
            for i,s in enumerate(it['slides'] if vid else it['slides'][:1]):
                h=f"<!doctype html><html><head><meta charset=utf-8>{links}<style>{css(H)}</style></head><body style='--bg:{s.get('bg','#fde3c7')}'><div class=sheet><div class=tape></div><div class=tag>{s['tag']}</div><h1>{s['title']}</h1><svg class=ill viewBox='0 0 880 640'>{DEFS}{expand(s.get('svg',''))}</svg></div><div class=bubble>{s.get('sub','')}</div><div class=foot><img src='data:image/png;base64,{logo}'>アセットボックス</div></body></html>"
                hp=work/f"{it['id']}_{i}.html"; hp.write_text(h)
                pg.goto(hp.as_uri()); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(500)
                pp=work/f"{it['id']}_{i}.png"; pg.screenshot(path=str(pp)); pngs.append(pp)
            pg.close()
            if not vid:
                from PIL import Image
                Image.open(pngs[0]).convert('RGB').save(out/f"{it['id']}.jpg",quality=90); print('ok',it['id']+'.jpg'); continue
            wav=work/f"{it['id']}.wav"; durs=tts([s['say'] for s in it['slides']],wav)
            lst=work/f"{it['id']}_list.txt"
            with open(lst,'w') as f:
                for i,(pp,d) in enumerate(zip(pngs,durs)):
                    vf=f'format=yuv420p,loop=-1:1,trim=duration={d:.3f},fade=t=in:st=0:d=0.25'+(f',fade=t=out:st={d-0.5:.3f}:d=0.5' if i==len(durs)-1 else '')
                    tmp=work/f"t_{it['id']}_{i}.mp4"; fin=work/f"v_{it['id']}_{i}.mp4"
                    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',str(pp),'-vf',vf,'-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-r','30',str(tmp)],check=True)
                    os.replace(tmp,fin); f.write(f"file '{fin}'\n")
            silent=work/f"{it['id']}_v.mp4"; tmp=out/f"{it['id']}.tmp.mp4"
            subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(silent)],check=True)
            subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(silent),'-i',str(wav),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',str(tmp)],check=True)
            os.replace(tmp,out/f"{it['id']}.mp4"); print('ok',it['id']+'.mp4',round(sum(durs),1),'秒')
        b.close()
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
