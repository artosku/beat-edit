"""Beat-sync edit: cut shots from source video(s) onto the beat grid of a song.
    python edit.py <edit.json> [--size 1920x1080] [--out file.mp4] [--landscape]
Shot: {"in": source_sec, "beats": n, "speed": 1.0, "fx": ["flash","punch","shake","pulse","drift","push","xfade","dip","fadeout","fadelong","bump","lift"], "note": ""}
Effects are applied on the landscape frame; rotate=true turns it 90 deg clockwise into 9:16."""
import sys,json,subprocess,argparse,math,os,numpy as np
from PIL import Image,ImageEnhance
a=argparse.ArgumentParser();a.add_argument('cfg');a.add_argument('--size',default='1920x1080');a.add_argument('--out');a.add_argument('--landscape',action='store_true');a=a.parse_args()
c=json.load(open(a.cfg,encoding='utf-8'));base=os.path.dirname(os.path.abspath(a.cfg))
P=lambda p:p if os.path.isabs(p) else os.path.join(base,p)
W,H=map(int,a.size.split('x'))
if a.landscape: c['rotate']=False;a.out=a.out or c['out'].replace('.mp4','_landscape.mp4')
fps=c.get('fps',60);beat=60/c['bpm']
t0=max(0.0,c['offset']+c['startBeat']*beat);total=sum(s['beats'] for s in c['shots'])*beat
out=P(a.out or c['out']);os.makedirs(os.path.dirname(out),exist_ok=True)
ow,oh=(H,W) if c.get('rotate') else (W,H)
enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{ow}x{oh}','-r',str(fps),'-i','-',
 '-ss',f'{t0:.4f}','-t',f'{total:.4f}','-i',P(c['music']),'-map','0:v','-map','1:a',
 '-af',f'afade=t=in:d=0.04,afade=t=out:st={total-c.get('audioFade',0.6):.3f}:d={c.get('audioFade',0.6)}',
 '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18',
 '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
cum=0;done=0;prev=None
def vf(src,sp):
    j=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation','-of','json',src],capture_output=True,text=True,check=True).stdout)['streams'][0]
    w,h=j['width'],j['height'];r=next((d.get('rotation',0) for d in j.get('side_data_list',[]) if 'rotation' in d),0)
    if abs(int(r))==90: w,h=h,w
    head=f'[0:v]setpts=(PTS-STARTPTS)/{sp},fps={fps}'
    if abs(w/h-W/H)<0.03: return head+f',scale={W}:{H}:flags=lanczos:in_color_matrix=bt709[v]'
    # other shape (portrait clip): whole picture in the middle over a blurred copy of itself
    return head+f',split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=30,eq=brightness=-0.12[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]'
for i,s in enumerate(c['shots']):
    start=cum*beat;cum+=s['beats'];n=round(cum*beat*fps)-done;done+=n
    sp=s.get('speed',1.0);fx=s.get('fx',[]);need=n/fps*sp
    raw=subprocess.run(['ffmpeg','-v','error','-ss',f"{s['in']:.3f}",'-i',P(s.get('src',c['source'])),'-t',f'{need+0.2:.3f}','-an',
       '-filter_complex',vf(P(s.get('src',c['source'])),sp),'-map','[v]','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    fs=W*H*3;got=len(raw)//fs
    for k in range(n):
        j=min(k,got-1);im=Image.frombytes('RGB',(W,H),raw[j*fs:(j+1)*fs])
        t=k/fps;gt=start+t;bp=(t0+gt-c['offset'])%beat   # seconds since last beat
        z=1.0;dx=dy=0.0
        if 'punch' in fx: z+=0.14*math.exp(-t/0.07)
        if 'drift' in fx: z+=0.05*k/n
        if 'bump' in fx: z+=0.06*math.exp(-t/0.09)
        if 'push' in fx: z+=0.16*(k/n)**2
        if 'pulse' in fx: z+=0.035*math.exp(-bp/0.09)
        if 'shake' in fx:
            e=math.exp(-t/0.12);z+=0.06*e;dx=math.sin(t*95)*0.016*W*e;dy=math.cos(t*77)*0.020*H*e
        if z>1.001:
            cw,ch=W/z,H/z;x=(W-cw)/2+dx;y=(H-ch)/2+dy
            x=min(max(x,0),W-cw);y=min(max(y,0),H-ch)
            im=im.resize((W,H),Image.BICUBIC,box=(x,y,x+cw,y+ch))
        if 'punch' in fx and t<0.07:   # short radial blur on the hit
            for q in (1.04,1.08):
                cw,ch=W/q,H/q;im=Image.blend(im,im.resize((W,H),Image.BILINEAR,box=((W-cw)/2,(H-ch)/2,(W+cw)/2,(H+ch)/2)),0.35*(1-t/0.07))
        im=ImageEnhance.Color(im).enhance(1.12);im=ImageEnhance.Contrast(im).enhance(1.05)
        if 'lift' in fx: im=im.point([int(255*(v/255)**0.78) for v in range(256)]*3)
        if 'flash' in fx: 
            v=0.85*math.exp(-t/0.075)
            if v>0.02: im=Image.blend(im,Image.new('RGB',(W,H),(255,255,255)),v)
        m=1.0
        if 'dip' in fx: m=min(1,t/0.35)
        if 'fadeout' in fx: m=min(m,max(0,(n-k)/(0.45*fps)))
        if 'fadelong' in fx: m=min(m,max(0,(n-k)/(1.4*fps)))
        if m<1: im=Image.blend(Image.new('RGB',(W,H)),im,m)
        if 'xfade' in fx and prev is not None and t<0.45: im=Image.blend(prev,im,t/0.45)
        if k==n-1: last=im
        if c.get('rotate'): im=im.transpose(Image.ROTATE_270)
        enc.stdin.write(im.tobytes())
    prev=last
    print(f"{i+1:2d} t={start:6.3f} src={s['in']:7.2f} frames={n} got={got} {s.get('note','')}",flush=True)
enc.stdin.close();enc.wait();print('done',out,round(total,3),done)
