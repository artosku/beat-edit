"""Lyric beat edit with speed ramps: slow motion, fast, reverse, freeze, plus word-by-word lyrics (max 2 words on screen).
    python ramp.py plan.json [--stills 3,10] [--workers 2]
shot: {"at": song_sec, "keys": [[u0,src_t0],...,[1,src_t1]], "zoom":[z0,z1], "focus":[x,y], "fx":[flash,fade,dissolve,rewind,frost,hit]}
keys map normalised shot time to source time (smooth monotone spline), so falling values play backwards and flat values freeze.
Captions come from words.json made by lyrics.py (the user's audio); this script never needs the words typed in."""
import argparse,json,math,os,shutil,subprocess,sys,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
from scipy.interpolate import PchipInterpolator
HERE=os.path.dirname(os.path.abspath(__file__));INTER=os.path.join(HERE,'..','fonts','Inter.ttf')
W,H=1920,1080
def load(p):
    c=json.load(open(p,encoding='utf-8'));c['_base']=os.path.dirname(os.path.abspath(p));fps=c['fps'];a=c['shots']
    for i,s in enumerate(a):
        end=a[i+1]['at'] if i+1<len(a) else c['end']
        s['_f0']=round((s['at']-c['start'])*fps);s['_n']=round((end-c['start'])*fps)-s['_f0']
    c['_words']=json.load(open(os.path.join(c['_base'],c['words']),encoding='utf-8'))
    prev=None
    for w in c['_words']:                                   # repair words the recogniser gave no length
        if w['e']-w['s']<0.08:
            if prev: w['s']=min(w['s'],prev['e']);w['e']=max(w['e'],prev['e']+0.35)
            else: w['e']=w['s']+0.35
        prev=w
    use=[w for w in c['_words'] if c['start']-0.1<=w['s']<c['end']-0.05];G=[];i=0
    while i<len(use):                                       # groups of at most two words, never across a phrase or a long gap
        g=[use[i]]
        if i+1<len(use) and use[i+1]['line']==use[i]['line'] and use[i+1]['s']-use[i]['e']<0.5 and not use[i]['w'].endswith((',','.')): g.append(use[i+1])
        G.append(g);i+=len(g)
    c['_groups']=G;return c
def P(c,p): return p if os.path.isabs(p) else os.path.join(c['_base'],p)
_f={}
def font(c,size):
    f=ImageFont.truetype(c.get('font','C:/Windows/Fonts/GARAIT.TTF'),size);return f
def word_img(c,txt,size,on):
    k=(txt,size,on)
    if k not in _f:
        st=c.get('lyricStyle',{});f=font(c,size);d=ImageDraw.Draw(Image.new('L',(1,1)));wid=int(d.textlength(txt,font=f))+130;h=int(size*1.5)+90
        def draw(col,dy=0,sw=0):
            im=Image.new('RGBA',(wid,h),(0,0,0,0));ImageDraw.Draw(im).text((65,45+dy),txt,font=f,fill=col,stroke_width=sw,stroke_fill=col);return im
        out=draw((2,10,28,235),4,2).filter(ImageFilter.GaussianBlur(10))
        if on:
            out.alpha_composite(draw(tuple(st.get('glow',[96,178,255]))+(255,),0,3).filter(ImageFilter.GaussianBlur(17)))
            fill=draw((255,255,255,255));grad=Image.new('RGBA',(wid,h))
            gd=ImageDraw.Draw(grad)
            for y in range(h):
                q=min(1,max(0,(y-45-size*0.25)/(size*0.85)));gd.line([(0,y),(wid,y)],fill=(int(255-80*q),int(255-35*q),255,255))
            grad.putalpha(fill.getchannel('A'));out.alpha_composite(grad)
        else: out.alpha_composite(draw(tuple(st.get('idle',[196,220,246]))+(st.get('idleAlpha',212),)))
        _f[k]=(out,wid-130)
    return _f[k]
def shard(d,x,y,r,al):
    """four point ice star, the motif of her crown and magic"""
    for rr,a in ((r*1.0,1.0),(r*0.5,0.8)):
        ang=0 if rr==r else math.pi/4
        pts=[(x+math.cos(ang+i*math.pi/4)*(rr if i%2==0 else rr*0.13)*(0.62 if i%4==0 and rr==r else 1),y+math.sin(ang+i*math.pi/4)*(rr if i%2==0 else rr*0.13)) for i in range(8)]
        d.polygon(pts,fill=(225,243,255,int(al*a*255)))
_sc={}
def scrim(im,c,width,al):
    """soft shade only around the words (no visible band across the picture)"""
    w=int(width//80*80+80)
    if w not in _sc:
        m=Image.new('L',(w+520,520),0);ImageDraw.Draw(m).ellipse([170,200,w+350,320],fill=int(255*c.get('scrim',0.4)))
        _sc[w]=m.filter(ImageFilter.GaussianBlur(52))
    m=_sc[w]
    if al<1: m=m.point(lambda v:int(v*al))
    im.paste((6,18,44),(int(W/2-m.width/2),int(H*c.get('lyricY',0.82)-m.height/2)),m)
def lyrics(im,c,t):
    G=c['_groups']
    for gi,g in enumerate(G):
        a=g[0]['s']-0.08;nxt=G[gi+1][0]['s']-0.08 if gi+1<len(G) else c['end'];b=min(nxt,g[-1]['e']+0.6)
        if not a<=t<b: continue
        size=c.get('lyricSize',128);words=[w['w'].lower().strip(',.?!') for w in g]
        cur=max([j for j,w in enumerate(g) if t>=w['s']-0.06] or [0])
        widths=[word_img(c,x,size,False)[1] for x in words];gap=int(size*0.36);total=sum(widths)+gap*(len(g)-1);x=W/2-total/2;cy=H*c.get('lyricY',0.83)
        p=min(1,(t-a)/0.28);p=1-(1-p)**3;al=min(1.0,p*1.4)
        if t>b-0.14 and b<nxt-0.01: al*=max(0,(b-t)/0.14)
        scrim(im,c,total,max(0,min(1,al)))
        d=ImageDraw.Draw(im,'RGBA')
        for j,(wd,wi) in enumerate(zip(words,widths)):
            on=j==cur;img,_=word_img(c,wd,size,on);cx=x+wi/2
            if c.get('calm'):
                lit=0.0
                if on: lit=min(1,max(0,(t-g[j]['s']+0.1)/0.14))
                elif j<cur: lit=max(0,1-(t-g[cur]['s']+0.1)/0.2)
                img=Image.blend(word_img(c,wd,size,False)[0],word_img(c,wd,size,True)[0],lit);dy=(1-p)*10
            else:
                dy=(1-p)*18
                if on:
                    q=min(1,max(0,(t-g[j]['s']+0.06)/0.24));e=1-(1-q)**3
                    img=img.resize((int(img.width*(1.16-0.08*e)),int(img.height*(1.16-0.08*e))),Image.LANCZOS)
                    if q<0.7: img=img.filter(ImageFilter.GaussianBlur(7*(1-q/0.7)))
                    shard(d,cx,cy-size*0.78,size*0.2*e,al*e)
            if al<1: img=img.copy();img.putalpha(img.getchannel('A').point(lambda v:int(v*max(0,al))))
            im.paste(img,(int(cx-img.width/2),int(cy-img.height/2+dy)),img);x+=wi+gap
        return
TDUR={'dissolve':0.3,'veil':0.34,'frost':0.4,'swipe':0.34,'zoom':0.34}
def transition(kind,A,B,p):
    e=p*p*(3-2*p);bump=math.sin(math.pi*p)
    if kind=='dissolve': return Image.blend(A,B,e)
    if kind=='veil': return Image.blend(A,B,e).filter(ImageFilter.GaussianBlur(22*bump))
    if kind=='frost':
        m=Image.blend(A,B,e).filter(ImageFilter.GaussianBlur(10*bump));return Image.blend(m,Image.new('RGB',(W,H),(218,240,255)),0.34*bump**2)
    if kind=='zoom':
        q=crop(A,1+0.35*e,[0.5,0.45]) if p<0.5 else crop(B,1+0.3*(1-e),[0.5,0.45]);return Image.blend(q,crop(q,1.07,[0.5,0.45]),0.5*bump).filter(ImageFilter.GaussianBlur(9*bump))
    if kind=='swipe':
        edge=-500+e*(W+1000);m=Image.new('L',(W//4,H//4),0);ImageDraw.Draw(m).polygon([(0,0),((edge+260)/4,0),((edge-260)/4,H//4),(0,H//4)],fill=255)
        m=m.filter(ImageFilter.GaussianBlur(14)).resize((W,H));o=A.copy();o.paste(B,(0,0),m)
        g=Image.new('L',(W//4,H//4),0);ImageDraw.Draw(g).line([((edge+260)/4,0),((edge-260)/4,H//4)],fill=255,width=22)
        g=g.filter(ImageFilter.GaussianBlur(12)).resize((W,H)).point(lambda v:int(v*bump));o.paste((226,244,255),(0,0),g);return o
    return B
def snow(im,c,T):
    n=c.get('snow',70)
    if not n: return
    r=np.random.default_rng(5);lay=Image.new('RGBA',(W//2,H//2),(0,0,0,0));d=ImageDraw.Draw(lay)
    for i in range(n):
        x0,y0,s,v=r.uniform(0,960),r.uniform(0,540),r.uniform(0.8,3.4),r.uniform(18,55)
        y=(y0+T*v)%560-10;x=(x0+math.sin(T*0.9+i)*14+T*9)%980-10
        d.ellipse([x-s,y-s,x+s,y+s],fill=(255,255,255,int(60+45*s)))
    lay=lay.filter(ImageFilter.GaussianBlur(0.8)).resize((W,H),Image.BILINEAR);im.paste(lay,(0,0),lay)
def extract(c,i):
    s=c['shots'][i];ts=[k[1] for k in s['keys']];lo,hi=min(ts)-0.05,max(ts)+0.1;d=os.path.join(c['_base'],'frames',f'{i:02d}');shutil.rmtree(d,ignore_errors=True);os.makedirs(d)
    src=P(c,s.get('src',c['source']));rate=60;scale=f'scale={W}:{H}:flags=lanczos:in_color_matrix=bt709:out_range=pc'
    if s.get('smooth') and not c.get('_preview'):
        rate=120;mi=os.path.join(c['_base'],'mi',f'{lo:.2f}_{hi:.2f}.mp4');os.makedirs(os.path.dirname(mi),exist_ok=True)
        if not os.path.exists(mi):
            subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{lo:.3f}','-i',src,'-t',f'{hi-lo:.3f}','-an','-vf','minterpolate=fps=120:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=fdiff','-c:v','libx264','-preset','ultrafast','-crf','10',mi+'.part.mp4'],check=True)
            os.replace(mi+'.part.mp4',mi)
        subprocess.run(['ffmpeg','-v','error','-i',mi,'-vf',scale,'-q:v','2','-threads','2',os.path.join(d,'%05d.jpg')],check=True)
    else:
        subprocess.run(['ffmpeg','-v','error','-ss',f'{lo:.3f}','-i',src,'-t',f'{hi-lo:.3f}','-an','-vf','fps=60,'+scale,'-q:v','2','-threads','2',os.path.join(d,'%05d.jpg')],check=True)
    return d,lo,len(os.listdir(d)),rate
def shot_frames(c,i,only=None):
    s=c['shots'][i];fps=c['fps'];n=s['_n'];d,lo,cnt,rate=extract(c,i);k=np.array(s['keys'],float);spl=PchipInterpolator(k[:,0],k[:,1]);cache={}
    def fr(j):
        j=min(max(j,0),cnt-1)
        if j not in cache:
            if len(cache)>6: cache.pop(next(iter(cache)))
            cache[j]=Image.open(os.path.join(d,f'{j+1:05d}.jpg')).convert('RGB')
        return cache[j]
    prev=None
    if (s.get('trans') or 'dissolve' in s.get('fx',[])) and i:
        q=c['shots'][i-1];pd,plo,pc=extract_cache(c,i-1);prev=Image.open(os.path.join(pd,f"{min(max(int((q['keys'][-1][1]-plo)*60),0),pc-1)+1:05d}.jpg")).convert('RGB')
        prev=crop(prev,q.get('zoom',[1,1])[1],q.get('focus',[0.5,0.45]))
    for f in (range(n) if only is None else [only]):
        u=f/max(1,n-1);t=f/fps;T=s['at']+t;im=fr(int(round((float(spl(u))-lo)*rate)))
        z0,z1=s.get('zoom',[1.0,1.06]);e=u if c.get('calm') else u*u*(3-2*u);z=z0+(z1-z0)*e;fx=s.get('fx',[])
        beat=60/c['bpm'];ph=(T-c['offset']-c.get('accentBeat',0)*beat)%(beat*c.get('accentEvery',4))
        z*=1+c.get('accentZoom',0.05)*math.exp(-ph/0.11)
        if 'hit' in fx: z*=1+0.14*math.exp(-t/0.12)
        for st,amt in s.get('steps',[]):                      # the camera moves in on every sung word
            if t>=st:
                q=min(1,(t-st)/0.2);z*=1+amt*(1-(1-q)**3)
        im=crop(im,min(z,1.55),s.get('focus',[0.5,0.45]))
        if 'rewind' in fx:
            a=np.asarray(im).copy();px=int(14+8*math.sin(t*40));a[...,0]=np.roll(a[...,0],px,1);a[...,2]=np.roll(a[...,2],-px,1)
            for q in range(5):
                y=int((t*900+q*230)%1060);a[y:y+16]=np.roll(a[y:y+16],60 if q%2 else -60,1)
            im=Image.fromarray(a)
        im=ImageEnhance.Color(im).enhance(c.get('sat',1.12));im=ImageEnhance.Contrast(im).enhance(c.get('contrast',1.06))
        if 'frost' in fx:
            q=min(1,max(0,(T-s['frostAt'])/0.45)) if 'frostAt' in s else min(1,max(0,(u-0.45)/0.35))
            if q>0:
                a=np.asarray(im,np.float32);yy,xx=np.ogrid[0:H,0:W];r=np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2-0.25)/1.2,0,1)[...,None]
                gray=a.mean(2,keepdims=True);a=a*(1-0.4*q)+(gray*np.array([0.82,0.95,1.18]))*0.4*q;a=a+(np.array([225,242,255])-a)*r*q*0.8;im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
        kind=s.get('trans','dissolve');dur=TDUR.get(kind,0.4)
        if prev is not None and t<dur: im=transition(kind,prev,im,(t+0.5/fps)/dur)
        if 'flash' in fx and t<0.35: im=Image.blend(im,Image.new('RGB',(W,H),(235,248,255)),0.9*(1-t/0.35)**2)
        snow(im,c,T)
        if i==0 and t<0.5: im=Image.blend(Image.new('RGB',(W,H)),im,t/0.5)
        if i==len(c['shots'])-1 and t>n/fps-c.get('fadeOut',0.4): im=Image.blend(Image.new('RGB',(W,H)),im,max(0,(n/fps-t)/c.get('fadeOut',0.4)))
        lyrics(im,c,T);yield im
    shutil.rmtree(d,ignore_errors=True)
def crop(im,z,focus):
    if z<=1.001: return im
    cw,ch=W/z,H/z;x=min(max(W*focus[0]-cw/2,0),W-cw);y=min(max(H*focus[1]-ch/2,0),H-ch);return im.resize((W,H),Image.BICUBIC,box=(x,y,x+cw,y+ch))
def extract_cache(c,i):
    s=c['shots'][i];q=s['keys'][-1][1];d=os.path.join(c['_base'],'frames',f'prev{i:02d}');os.makedirs(d,exist_ok=True)
    subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{q:.3f}','-i',P(c,s.get('src',c['source'])),'-frames:v','1','-vf',f'scale={W}:{H}:flags=lanczos','-q:v','2',os.path.join(d,'00001.jpg')],check=True)
    return d,q,1
def segment(a):
    plan,i=a;c=load(plan);out=os.path.join(c['_base'],'seg',f'{i:02d}.mp4')
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(c['fps']),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','17','-threads','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out],stdin=subprocess.PIPE)
    for im in shot_frames(c,i): enc.stdin.write(im.tobytes())
    enc.stdin.close();enc.wait()
    if enc.returncode: raise RuntimeError('encode failed')
    return i
def prepare(a):
    plan,i=a;c=load(plan);shutil.rmtree(extract(c,i)[0],ignore_errors=True);return i
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('plan');a.add_argument('--stills');a.add_argument('--workers',type=int,default=2);a.add_argument('--only',help='re-render just these shots, then assemble');a.add_argument('--prepare',help='only build the smooth slow-motion cache for shots a-b');a=a.parse_args()
    c=load(a.plan);os.makedirs(os.path.join(c['_base'],'seg'),exist_ok=True)
    if a.stills:
        c['_preview']=True
        tiles=[]
        for tm in map(float,a.stills.split(',')):
            i=max(j for j,s in enumerate(c['shots']) if s['at']<=tm);f=min(c['shots'][i]['_n']-1,int((tm-c['shots'][i]['at'])*c['fps']))
            tiles.append(next(shot_frames(c,i,f)).resize((640,360)))
        S=Image.new('RGB',(1920,360*((len(tiles)+2)//3)))
        for j,t in enumerate(tiles): S.paste(t,((j%3)*640,(j//3)*360))
        S.save(os.path.join(c['_base'],'an','stills.jpg'),quality=87);print('stills ok');sys.exit()
    if a.prepare:
        x,y=map(int,a.prepare.split('-'));todo=[(os.path.abspath(a.plan),i) for i in range(x,min(y+1,len(c['shots'])))]
        with Pool(a.workers) as pool:
            for i in pool.imap_unordered(prepare,todo): print('prepared',i,flush=True)
        sys.exit()
    todo=[int(q) for q in a.only.split(',')] if a.only else range(len(c['shots']))
    with Pool(a.workers) as pool:
        for n,i in enumerate(pool.imap_unordered(segment,[(os.path.abspath(a.plan),i) for i in todo])): print(f"{n+1}/{len(c['shots'])} shot {i}",flush=True)
    lst=os.path.join(c['_base'],'seg','list.txt');open(lst,'w').write(''.join(f"file '{i:02d}.mp4'\n" for i in range(len(c['shots']))))
    out=P(c,c['out']);os.makedirs(os.path.dirname(out),exist_ok=True);total=c['end']-c['start']
    audio=['-ss',f"{c['start']:.3f}",'-t',f'{total:.3f}','-i',P(c,c['music'])];af=f"afade=t=in:d=0.12,afade=t=out:st={total-c.get('audioFade',0.25):.3f}:d={c.get('audioFade',0.25)}"
    if c.get('tail'):
        from scipy.signal import fftconvolve
        sr=48000;cut=c['tail']['cut'];extra=c['tail']['seconds']
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',f"{c['start']:.3f}",'-t',f"{cut-c['start']:.3f}",'-i',P(c,c['music']),'-ac','2','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
        y=np.zeros((int(total*sr),2),np.float32);n=min(len(x),len(y));y[:n]=x[:n]
        src=x[-int(0.55*sr):].copy();src[:int(0.1*sr)]*=np.linspace(0,1,int(0.1*sr))[:,None]
        L_=int(extra*sr);t_=np.arange(L_)/sr;rng=np.random.default_rng(3)
        for ch in range(2):
            ir=rng.standard_normal(L_)*np.exp(-t_*3.2);ir/=np.sqrt((ir**2).sum());wet=fftconvolve(src[:,ch],ir)*0.9
            s0=n-len(src);m=min(len(wet),len(y)-s0);g=np.ones(m);r0=int(0.5*sr);g[:r0]=np.linspace(0,1,r0)**2;y[s0:s0+m,ch]+=(wet[:m]*g).astype(np.float32)
        k=int(0.03*sr);y[n-k:n]-=x[n-k:n]*(1-np.linspace(1,0,k))[:,None];f_=int(0.45*sr);y[-f_:]*=np.linspace(1,0,f_)[:,None]
        wav=os.path.join(c['_base'],'seg','audio.f32');np.clip(y,-1,1).astype(np.float32).tofile(wav);audio=['-f','f32le','-ar',str(sr),'-ac','2','-i',wav];af='afade=t=in:d=0.12'
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,*audio,'-map','0:v','-map','1:a','-c:v','copy',
        '-af',af,'-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',out],check=True)
    print('done',out,round(total,2))
