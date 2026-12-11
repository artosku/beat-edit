"""Check an edit plan before rendering, or make a contact sheet of the rendered result.
    python check.py edit.json                 warnings: internal cuts, static banners, black, reuse, length, short/long
    python check.py edit.json --sheet out.jpg frames of the rendered file, upright"""
import argparse,glob,json,os,subprocess
a=argparse.ArgumentParser();a.add_argument('cfg');a.add_argument('--sheet');a=a.parse_args()
c=json.load(open(a.cfg,encoding='utf-8'));base=os.path.dirname(os.path.abspath(a.cfg));beat=60/c['bpm']
scans={}
for f in glob.glob(os.path.join(base,'an','*_scan.json')):
    s=json.load(open(f));scans[os.path.normcase(s['video'])]=s
total=0;used=[];warn=0
clips={}
cj=os.path.join(base,'an','clips.json')
if os.path.exists(cj): clips={os.path.normcase(i['file']):i['dur'] for i in json.load(open(cj))}
for i,s in enumerate(c['shots']):
    sp=s.get('speed',1.0);L=s['beats']*beat*sp;x,y=s['in'],s['in']+L;f=s.get('src',c['source']);sc=scans.get(os.path.normcase(os.path.abspath(os.path.join(base,f))));w=[]
    if sc:
        inner=[round(t,2) for t in sc['cuts'] if x+0.05<t<y-0.05]
        if inner: w.append(f'cut/flash inside at {inner[:5]}')
        for q in sc['shots']:
            if q['flag'] and min(y,q['out'])-max(x,q['in'])>0.2: w.append(f"{q['flag']} source {q['in']}-{q['out']}")
    elif os.path.normcase(os.path.abspath(os.path.join(base,f))) in clips:
        d=clips[os.path.normcase(os.path.abspath(os.path.join(base,f)))]
        if y>d-0.02: w.append(f'clip is only {d:.2f}s, needs {y:.2f}')
    else: w.append('no scan for this source (run prep.py / clips.py)')
    for j,(ff,u,v) in enumerate(used):
        if ff==f and min(y,v)-max(x,u)>0.1: w.append(f'reuses footage of shot {j+1}')
    used.append((f,x,y));print(f"{i+1:2d} t={total*beat:6.2f} beats={s['beats']} src={x:7.2f}-{y:7.2f} {os.path.basename(f)} {s.get('note','')}"+(('   !! '+'; '.join(w)) if w else ''));warn+=len(w);total+=s['beats']
print(f'total {total} beats = {total*beat:.2f}s, warnings {warn}')
if a.sheet:
    out=os.path.join(base,c['out']);tr='transpose=2,' if c.get('rotate') else ''
    n=int(total*beat*3)+1;rows=(n+5)//6
    subprocess.run(['ffmpeg','-v','error','-y','-i',out,'-vf',f"fps=3,{tr}scale=240:-2,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='%{{pts\\:flt}}':fontsize=12:fontcolor=yellow:box=1:boxcolor=black,tile=6x{rows}",'-frames:v','1','-q:v','3',a.sheet],check=True);print('sheet:',a.sheet)
