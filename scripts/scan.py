"""Scan a video: cuts, motion per shot (static banners / title cards / black), overview sheets with timestamps.
    python scan.py <video> --out DIR [--every 1.5] [--name src]"""
import argparse,json,os,re,subprocess
import numpy as np
from PIL import Image,ImageDraw
a=argparse.ArgumentParser();a.add_argument('video');a.add_argument('--out',required=True);a.add_argument('--every',type=float,default=1.5);a.add_argument('--name',default='src');a=a.parse_args()
os.makedirs(a.out,exist_ok=True)
pr=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:format=duration','-of','json',a.video],capture_output=True,text=True,check=True).stdout)
w,h=pr['streams'][0]['width'],pr['streams'][0]['height'];dur=float(pr['format']['duration'])
r=subprocess.run(['ffmpeg','-v','info','-i',a.video,'-vf',"scale=320:-2,select='gt(scene,0.22)',showinfo",'-an','-f','null','-'],capture_output=True,text=True,errors='ignore')
cuts=[float(x) for x in re.findall(r'pts_time:([0-9.]+)',r.stderr)]
F=8;raw=subprocess.run(['ffmpeg','-v','error','-i',a.video,'-vf',f'fps={F},scale=64:36,format=gray','-an','-f','rawvideo','-'],capture_output=True,check=True).stdout
g=np.frombuffer(raw,np.uint8)[:len(raw)//2304*2304].reshape(-1,36,64).astype(np.int16)
diff=np.abs(np.diff(g,axis=0)).mean((1,2));mean=g.mean((1,2))
edges=[0.0]+cuts+[dur];shots=[]
for s,e in zip(edges,edges[1:]):
    if e-s<0.25: continue
    i,j=int((s+0.1)*F)+1,int((e-0.1)*F)
    if j-i<1: continue
    m=float(np.median(diff[i:j]));lum=float(mean[i:j].mean())
    flag='black' if lum<12 else ('static' if m<1.2 else '')
    shots.append({'in':round(s,2),'out':round(e,2),'motion':round(m,2),'flag':flag})
json.dump({'video':os.path.abspath(a.video),'width':w,'height':h,'duration':dur,'cuts':cuts,'shots':shots},open(os.path.join(a.out,f'{a.name}_scan.json'),'w'),indent=1)
tw,th=(256,int(256*h/w)//2*2) if w>=h else (int(256*w/h)//2*2,256);C,R=(6,8) if w>=h else (10,4)
raw=subprocess.run(['ffmpeg','-v','error','-i',a.video,'-vf',f'fps={1/a.every}:round=up,scale={tw}:{th}','-an','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
n=len(raw)//(tw*th*3);sheets=[]
for p in range((n+C*R-1)//(C*R)):
    S=Image.new('RGB',(C*tw,R*th))
    for k in range(C*R):
        i=p*C*R+k
        if i>=n: break
        im=Image.frombytes('RGB',(tw,th),raw[i*tw*th*3:(i+1)*tw*th*3]);d=ImageDraw.Draw(im);d.rectangle([0,0,46,11],fill='black');d.text((2,0),f'{i*a.every:.1f}',fill='yellow');S.paste(im,((k%C)*tw,(k//C)*th))
    f=os.path.join(a.out,f'{a.name}_{p+1:02d}.jpg');S.save(f,quality=86);sheets.append(f)
iv=np.diff(cuts) if len(cuts)>1 else []
print(f'{w}x{h} {dur:.1f}s  cuts {len(cuts)}  median shot {np.median(iv) if len(iv) else 0:.2f}s')
if dur<90: print('cuts:',' '.join(f'{c:.2f}' for c in cuts))
print('static/black shots (do not use):',' '.join(f"{s['in']}-{s['out']}({s['flag']})" for s in shots if s['flag']) or 'none')
print('sheets:');print('\n'.join(sheets))
