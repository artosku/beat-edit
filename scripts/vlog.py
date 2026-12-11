"""Vlog renderer: beat-grid shots + transitions + motion graphics + SFX + ducked music with the clips' own sound.
    python vlog.py plan.json [--only 3,4] [--stills 1.5,20] [--workers 4]
Every look decision lives in plan.json (written per project by the director step); this file only knows how to draw."""
import argparse,itertools,json,math,os,subprocess,sys,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import vlog_sfx
W,H,SR=1920,1080,48000
def load(cfg):
    c=json.load(open(cfg,encoding='utf-8'));c['_base']=os.path.dirname(os.path.abspath(cfg));B=60/c['bpm'];fps=c['fps'];t=0.0
    for s in c['shots']:
        s['_t']=t;t+=s['beats']*B;s['_f0']=round(s['_t']*fps);s['_n']=round(t*fps)-s['_f0']
    c['_total']=t;return c
def P(c,p): return p if os.path.isabs(p) else os.path.join(c['_base'],p)

# ---------- picture ----------
def stream(c,src,tin,n,speed):
    """frames one at a time, so memory stays small however long the shot is"""
    fps=c['fps'];fs=W*H*3
    p=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss',f'{max(0,tin):.3f}','-i',src,'-t',f'{n/fps*speed+0.3:.3f}','-an','-vf',
        f'setpts=(PTS-STARTPTS)/{speed},fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H}','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    last=None
    try:
        for i in range(n):
            raw=p.stdout.read(fs)
            if len(raw)==fs: last=np.frombuffer(raw,np.uint8).reshape(H,W,3)
            if last is None: raise RuntimeError(f'no frames from {src} at {tin}')
            yield last
    finally:
        p.stdout.close();p.kill();p.wait()
def decode(c,src,tin,n,speed): return list(stream(c,src,tin,n,speed))
_vig=None
def vignette(strength):
    global _vig
    if _vig is None:
        y,x=np.mgrid[0:H,0:W];r=((x/W-0.5)**2+(y/H-0.5)**2)*2;_vig=np.clip(r,0,1)[...,None].astype(np.float32)
    return (256*(1-strength*_vig)).astype(np.uint16)
def grader(c,first,s):
    g=dict(c.get('grade',{}));g.update(s.get('grade',{}))
    mean=float((first[::8,::8]@np.array([.299,.587,.114])).mean())/255
    gam=float(np.clip(math.log(g.get('target',0.44))/math.log(max(mean,0.05)),g.get('gmin',0.7),1.08))
    v=np.linspace(0,1,256)**gam;v=v+g.get('contrast',0.12)*(v-0.5)*(1-np.abs(2*v-1));v=g.get('black',0.015)+v*(1-g.get('black',0.015))
    warm=g.get('warm',0.05)
    luts=[np.clip(v*(1+warm)*255,0,255),np.clip(v*(1+warm*0.25)*255,0,255),np.clip((v*(1-warm)+0.018*(1-v))*255,0,255)]
    luts=[l.astype(np.uint8) for l in luts];vg=vignette(g.get('vignette',0.28));sat=g.get('sat',1.18)
    def fn(a):
        b=np.stack([luts[i][a[...,i]] for i in range(3)],-1)
        im=ImageEnhance.Color(Image.fromarray(b)).enhance(sat)
        return ((np.asarray(im,np.uint16)*vg)>>8).astype(np.uint8)
    return fn
def zoom(a,z,cx=0.5,cy=0.5,ang=0.0):
    im=Image.fromarray(a)
    if ang: im=im.rotate(ang,Image.BILINEAR,center=(W*cx,H*cy))
    if abs(z-1)<1e-3: return np.asarray(im)
    cw,ch=W/z,H/z;x=min(max(W*cx-cw/2,0),W-cw) if z>=1 else (W-cw)/2;y=min(max(H*cy-ch/2,0),H-ch) if z>=1 else (H-ch)/2
    return np.asarray(im.resize((W,H),Image.BILINEAR,box=(x,y,x+cw,y+ch)))
def hblur(a,px):
    px=int(px)
    if px<3: return a
    pad=np.pad(a,((0,0),(px//2+1,px//2),(0,0)),mode='edge').astype(np.uint32);cs=pad.cumsum(1)
    return ((cs[:,px:px+W]-cs[:,:W])//px).astype(np.uint8)
def radial(a,amt):
    if amt<0.005: return a
    acc=a.astype(np.uint16)
    for k in (1,2,3): acc=acc+zoom(a,1+amt*k/3)
    return (acc//4).astype(np.uint8)
def transition(kind,A,B,p):
    e=p*p*(3-2*p);bump=math.sin(math.pi*p)
    if kind in('whipL','whipR'):
        off=int(e*W);pair=np.concatenate([A,B] if kind=='whipL' else [B,A],1)
        x=off if kind=='whipL' else W-off
        return hblur(pair[:,x:x+W],bump*260)
    if kind=='zoom':
        return radial(zoom(A,1+e*1.4),bump*0.22) if p<0.5 else radial(zoom(B,1+(1-e)*1.0),bump*0.22)
    if kind=='spin':
        return radial(zoom(A,1+e*1.5,ang=-e*70),bump*0.15) if p<0.5 else radial(zoom(B,1+(1-e)*1.5,ang=(1-e)*70),bump*0.15)
    if kind=='iris':
        im=Image.fromarray(A.copy());m=Image.new('L',(W,H),0);r=e*1200
        ImageDraw.Draw(m).ellipse([W/2-r,H/2-r,W/2+r,H/2+r],fill=255);im.paste(Image.fromarray(B),(0,0),m)
        ImageDraw.Draw(im).ellipse([W/2-r,H/2-r,W/2+r,H/2+r],outline=(255,205,60),width=int(8+40*(1-p)));return np.asarray(im)
    if kind=='stripes':
        im=Image.fromarray((A if p<0.5 else B).copy());d=ImageDraw.Draw(im)
        for i,col in enumerate(((255,196,45),(240,92,62),(35,146,130))):
            q=min(max(p*1.35-i*0.12,0),1);x=-1700+q*4000
            d.polygon([(x,-20),(x+900-i*90,-20),(x+500-i*90,H+20),(x-400,H+20)],fill=col)
        return np.asarray(im)
    if kind=='slideUp':
        q=eo(p);off=int((1-q)*H);out=(zoom(A,1+0.06*q)*(1-0.45*q)).astype(np.uint8);out[off:]=B[:H-off];return out
    if kind=='blur':
        m=(A*(1-e)+B*e).astype(np.uint8);im=Image.fromarray(m).filter(ImageFilter.GaussianBlur(26*bump));return np.asarray(im)
    if kind=='burn':
        mix=(A*(1-e)+B*e).astype(np.float32);y,x=np.ogrid[0:H,0:W];g=np.exp(-(((x-W*(0.15+0.7*p))/620)**2+((y-H*0.4)/520)**2)).astype(np.float32)
        mix+=bump*(g[...,None]*np.array([255,150,50],np.float32));return np.clip(mix,0,255).astype(np.uint8)
    if kind=='glitch':
        out=(A if p<0.5 else B).copy();r=np.random.default_rng(int(p*1000))
        for _ in range(14):
            y=r.integers(0,H-90);h=r.integers(12,90);out[y:y+h]=np.roll(out[y:y+h],int(r.integers(-180,180)*bump),1)
        out[...,0]=np.roll(out[...,0],int(26*bump),1);out[...,2]=np.roll(out[...,2],-int(26*bump),1);return out
    if kind=='fade': return (A*(1-e)+B*e).astype(np.uint8)
    if kind=='flash':
        return np.clip(B+(255-B.astype(np.float32))*0.75*(1-p)**2,0,255).astype(np.uint8)
    return B

# ---------- motion graphics (clean, current style: one sans family, soft ease-out, no bounce, no stickers) ----------
INTER=os.path.join(HERE,'..','fonts','Inter.ttf')
def inter(size,wght):
    f=ImageFont.truetype(INTER,size)
    try: f.set_variation_by_axes([min(32,max(14,size)),wght])
    except Exception:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
def eo(p): p=min(max(p,0),1);return 1-(1-p)**4
def line_img(txt,size,wght,fill=(255,255,255),track=0.0,shadow=0.55):
    f=inter(size,wght);d=ImageDraw.Draw(Image.new('L',(1,1)));sp=track*size
    wid=int(sum(d.textlength(ch,font=f)+sp for ch in txt) if track else d.textlength(txt,font=f))+80;h=int(size*1.45)+40
    def draw(col,dy):
        im=Image.new('RGBA',(wid,h),(0,0,0,0));q=ImageDraw.Draw(im)
        if track:
            x=40
            for ch in txt: q.text((x,20+dy),ch,font=f,fill=col);x+=q.textlength(ch,font=f)+sp
        else: q.text((40,20+dy),txt,font=f,fill=col)
        return im
    out=draw((0,0,0,int(255*shadow)),size*0.04).filter(ImageFilter.GaussianBlur(max(4,size*0.09)))
    out.alpha_composite(draw(tuple(fill)+(255,),0));return out
def put(base,im,cx,cy,scale=1.0,alpha=1.0):
    if scale<=0.02 or alpha<=0.02: return
    if abs(scale-1)>0.004: im=im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))),Image.BILINEAR)
    if alpha<0.999: im=im.copy();im.putalpha(im.getchannel('A').point(lambda v:int(v*alpha)))
    base.paste(im,(int(cx-im.width/2),int(cy-im.height/2)),im)
def reveal(base,im,left,top,p,alpha=1.0):
    """text rises out of an invisible line (mask reveal)"""
    p=eo(p);dy=int((1-p)*im.height*0.75)
    if p<=0 or alpha<=0.02: return
    part=im.crop((0,0,im.width,max(1,im.height-dy)))
    if alpha<0.999: part=part.copy();part.putalpha(part.getchannel('A').point(lambda v:int(v*alpha)))
    base.paste(part,(int(left),int(top+dy)),part)
def scrim(base,o_x,strength):
    g=Image.new('L',(1,H),0)
    for y in range(H): g.putpixel((0,y),int(255*strength*max(0,(y/H-0.42)/0.58)**1.4))
    base.paste((8,6,5),(0,0),g.resize((W,H)))
def glass(base,box,radius,alpha):
    x0,y0,x1,y1=[int(v) for v in box];cx0,cy0=max(x0,0),max(y0,0);cx1,cy1=min(x1,W),min(y1,H)
    if cx1-cx0<4 or cy1-cy0<4 or alpha<=0.02: return
    blur=base.crop((cx0,cy0,cx1,cy1)).filter(ImageFilter.GaussianBlur(18));blur=Image.blend(blur,Image.new('RGB',blur.size,(18,15,13)),0.42)
    m=Image.new('L',(x1-x0,y1-y0),0);ImageDraw.Draw(m).rounded_rectangle([0,0,x1-x0-1,y1-y0-1],radius=radius,fill=int(255*alpha))
    base.paste(blur,(cx0,cy0),m.crop((cx0-x0,cy0-y0,cx1-x0,cy1-y0)))
def card(frame,w,radius=22):
    h=int(w*9/16);pic=Image.fromarray(frame).resize((w,h),Image.LANCZOS)
    im=Image.new('RGBA',(w+80,h+80),(0,0,0,0));sh=Image.new('RGBA',im.size,(0,0,0,0));ImageDraw.Draw(sh).rounded_rectangle([40,52,40+w,52+h],radius=radius,fill=(0,0,0,150));im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    m=Image.new('L',(w,h),0);ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],radius=radius,fill=255);im.paste(pic,(40,40),m)
    ImageDraw.Draw(im).rounded_rectangle([40,40,39+w,39+h],radius=radius,outline=(255,255,255,235),width=3);return im
def overlay(im,o,t,ctx):
    u=t-o.get('t',0);dur=o.get('dur',1.5)
    if u<0 or u>dur: return
    out=min(1,(dur-u)/0.22);k=o['type'];x=o.get('x',0.5)*W;y=o.get('y',0.5)*H;accent=tuple(ctx.c.get('accent',[255,196,92]))
    if k=='title':
        scrim(im,0,0.78*eo(u/0.6)*out);lines=o['text'].split('|');size=o.get('size',150);left=o.get('left',110)-40;top=o.get('top',0.9)*H-len(lines)*size*1.02-(90 if o.get('sub') else 0)
        d=ImageDraw.Draw(im,'RGBA')
        if o.get('kicker'): reveal(im,ctx.cached(('k',o['kicker']),lambda:line_img(o['kicker'].upper(),40,700,accent,0.26)),left,top-76,(u-0.05)/0.5,out)
        for i,l in enumerate(lines): reveal(im,ctx.cached(('t',l,size),lambda l=l:line_img(l,size,800,track=-0.025)),left,top+i*size*1.02,(u-0.12-i*0.12)/0.65,out)
        if o.get('sub'):
            yy=top+len(lines)*size*1.02+52;q=eo((u-0.55)/0.6)
            d.rectangle([left+40,yy,left+40+110*q,yy+5],fill=accent+(int(255*out),))
            reveal(im,ctx.cached(('s',o['sub']),lambda:line_img(o['sub'],48,500)),left+155,yy-55,(u-0.65)/0.55,out)
    elif k=='pop':      # reaction word: big clean type that settles in, no outline, no burst
        size=int(o.get('size',150)*0.86);p=eo(u/0.45)
        img=ctx.cached(('w',o['text'],size),lambda:line_img(o['text'].lower(),size,800,track=-0.02,shadow=0.75))
        put(im,img,x,y+(1-p)*38,1.14-0.14*p,min(1,u/0.14)*out)
        d=ImageDraw.Draw(im,'RGBA');q=eo((u-0.12)/0.4);lw=min(img.width-100,150)*q
        if lw>2: d.rounded_rectangle([x-lw/2,y+size*0.66,x+lw/2,y+size*0.66+6],radius=3,fill=accent+(int(255*out),))
    elif k=='caption':  # small line under the picture
        img=ctx.cached(('c',o['text']),lambda:line_img(o['text'],int(o.get('size',60)*1.12),600))
        reveal(im,img,x-img.width/2,y-img.height/2,u/0.5,out)
    elif k=='tag':
        p=eo(u/0.55);a=ctx.cached(('ta',o['time']),lambda:line_img(o['time'],46,700,accent,shadow=0));b=ctx.cached(('tb',o['text']),lambda:line_img(o['text'],46,500,shadow=0))
        wid=a.width+b.width-80;x0=84-(1-p)*60;y0=o.get('y',0.86)*H;al=p*out
        glass(im,(x0,y0-54,x0+wid,y0+54),54,al);put(im,a,x0+a.width/2-8,y0,1,al)
        ImageDraw.Draw(im,'RGBA').rectangle([x0+a.width-48,y0-22,x0+a.width-46,y0+22],fill=(255,255,255,int(110*al)))
        put(im,b,x0+a.width-72+b.width/2,y0,1,al)
    elif k=='ring':
        q=eo(u/0.7);rx,ry=o.get('rx',0.15)*W,o.get('ry',0.22)*H;d=ImageDraw.Draw(im,'RGBA')
        d.arc([x-rx,y-ry,x+rx,y+ry],-110,-110+360*q,fill=(255,255,255,int(235*out)),width=5)
    elif k=='callout':  # dot on the subject, thin line, small label on glass
        tx,ty=o['tx']*W,o['ty']*H;q=eo(u/0.45);d=ImageDraw.Draw(im,'RGBA');al=int(255*out)
        r=11*eo(u/0.3);d.ellipse([tx-r,ty-r,tx+r,ty+r],fill=(255,255,255,al));d.ellipse([tx-r*2.1,ty-r*2.1,tx+r*2.1,ty+r*2.1],outline=(255,255,255,int(al*0.5)),width=2)
        ex,ey=tx+(x-tx)*q,ty+(y-ty)*q;d.line([(tx,ty),(ex,ey)],fill=(255,255,255,al),width=3)
        if u>0.3:
            b=ctx.cached(('co',o['text']),lambda:line_img(o['text'],50,600,shadow=0));a2=eo((u-0.3)/0.35)*out
            glass(im,(x-b.width/2+8,y-50,x+b.width/2-8,y+50),50,a2);put(im,b,x,y,1,a2)
    elif k=='freeze':   # photo moment: freeze, white blink, picture becomes a rounded card
        if 'shot' not in ctx.mem: ctx.mem['shot']=ctx.frame.copy()
        bg=ctx.cached('fbg',lambda:Image.fromarray(ctx.mem['shot']).filter(ImageFilter.GaussianBlur(22)).point(lambda v:int(v*0.55)))
        im.paste(bg,(0,0));p=eo(u/0.5);put(im,ctx.cached('fc',lambda:card(ctx.mem['shot'],1440,30)),W/2,H/2-30,1.28-0.4*p)
        if o.get('text'):
            b=ctx.cached(('fz',o['text']),lambda:line_img(o['text'].upper(),32,600,track=0.3));put(im,b,W/2,H*0.925,1,eo((u-0.2)/0.4))
        if u<0.16: ImageDraw.Draw(im,'RGBA').rectangle([0,0,W,H],fill=(255,255,255,int(255*(1-u/0.16))))
    elif k=='grid':     # closing grid of moments
        ImageDraw.Draw(im,'RGBA').rectangle([0,0,W,H],fill=(10,8,7,int(190*eo(u/0.5))))
        items=o['items'];n=len(items);cw=400
        for i,it in enumerate(items):
            p=eo((u-0.09*i)/0.6)
            if p<=0: continue
            pic=ctx.cached(('g',i),lambda i=i,it=it:card(ctx.grab(it),cw,18));gx=W/2+(i-(n-1)/2)*(cw+34);put(im,pic,gx,H*0.36+(1-p)*140,1,p)
        lines=o.get('text','').split('|')
        for i,l in enumerate(lines):
            b=ctx.cached(('gt',l,i),lambda l=l,i=i:line_img(l,100 if i==0 else 46,800 if i==0 else 500,(255,255,255) if i==0 else accent,-0.02 if i==0 else 0.0))
            reveal(im,b,W/2-b.width/2,H*0.62+i*118,(u-0.45-0.15*i)/0.6,1.0)
class Ctx:
    def __init__(s,c): s.c=c;s.mem={};s.frame=None
    def cached(s,key,fn):
        if key not in s.mem: s.mem[key]=fn()
        return s.mem[key]
    def grab(s,it):
        a=decode(s.c,P(s.c,it['src']),it['in'],1,1.0)[0];return grader(s.c,a,{})(a)

# ---------- one shot ----------
TD={'blur':0.4,'whipL':0.3,'whipR':0.3,'zoom':0.34,'spin':0.4,'iris':0.4,'stripes':0.5,'slideUp':0.3,'burn':0.6,'glitch':0.26,'fade':0.4,'flash':0.35}
def shot_frames(c,i):
    s=c['shots'][i];fps=c['fps'];n=s['_n'];sp=s.get('speed',1.0);ctx=Ctx(c)
    if 'panels' in s:
        parts=[stream(c,P(c,q['src']),q['in'],n,sp) for q in s['panels']];firsts=[next(p) for p in parts];gs=[grader(c,f,s) for f in firsts];m=len(parts)
        parts=[itertools.chain([f],p) for f,p in zip(firsts,parts)]
    else:
        src0=stream(c,P(c,s['src']),s['in'],n,sp);first=next(src0);g=grader(c,first,s);main=itertools.chain([first],src0)
    tr=s.get('trans');tn=int(TD.get(tr,0)*fps) if tr and i>0 else 0;prev=None
    if tn:
        q=c['shots'][i-1];src=q.get('src') or q['panels'][-1]['src'];qin=q.get('in',q.get('panels',[{}])[-1].get('in',0));qs=q.get('speed',1.0)
        pr=decode(c,P(c,src),qin+q['_n']/fps*qs,tn,qs);pg=grader(c,decode(c,P(c,src),qin,1,qs)[0],q);prev=[pg(a) for a in pr]
    for k in range(n):
        t=k/fps
        cur=[next(p) for p in parts] if 'panels' in s else next(main)
        if 'panels' in s:
            base=Image.new('RGB',(W,H),(250,247,240));pw=(W-(m+1)*14)//m
            for j in range(m):
                q=t-j*c.get('panelDelay',0.16)
                if q<0: continue
                a=gs[j](cur[j]);pan=s['panels'][j];cx=pan.get('cx',0.5);x0=int(min(max(W*cx-pw/2,0),W-pw))
                tile=Image.fromarray(zoom(a,1.05+0.06*k/n)).crop((x0,0,x0+pw,H-28))
                yy=14+int((1-eo(q/0.5))*(H if j%2==0 else -H));base.paste(tile,(14+j*(pw+14),yy))
            a=np.asarray(base)
        else:
            a=g(cur)
        z=1.0;cx,cy=s.get('focus',[0.5,0.45]);dx=dy=0.0
        for fx in s.get('fx',[]):
            if fx=='push': z*=1+0.1*k/n
            elif fx=='pull': z*=1.12-0.1*k/n
            elif fx=='bump': z*=1+0.07*math.exp(-t/0.1)
            elif fx=='beat': z*=1+0.035*math.exp(-(((s['_t']+t)+c.get('beatPhase',0))%(60/c['bpm']))/0.1)
            elif fx=='shake': e=math.exp(-t/0.18);z*=1+0.1*e;dx=math.sin(t*90)*0.012*e;dy=math.cos(t*71)*0.015*e
        for q in s.get('punchin',[]):
            if t>=q['t']: z*=1+(q['z']-1)*eo((t-q['t'])/0.4);cx,cy=q.get('focus',[cx,cy])
        if z>1.001 or dx or dy: a=zoom(a,z,cx+dx,cy+dy)
        if k<tn: a=transition(tr,prev[k],a,(k+1)/(tn+1))
        ctx.frame=a;im=Image.fromarray(np.ascontiguousarray(a))
        for o in s.get('overlays',[]): overlay(im,o,t,ctx)
        if s.get('fadeOut') and t>n/fps-s['fadeOut']: im=Image.blend(Image.new('RGB',(W,H)),im,max(0,(n/fps-t)/s['fadeOut']))
        if s.get('fadeIn') and t<s['fadeIn']: im=Image.blend(Image.new('RGB',(W,H)),im,t/s['fadeIn'])
        yield k,im
def segment(a):
    cfg,i=a;c=load(cfg);out=os.path.join(c['_base'],'seg',f'{i:03d}.mp4');tmp=out+'.part.mp4'
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(c['fps']),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v','libx264','-preset','veryfast','-crf','17','-threads','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',tmp],stdin=subprocess.PIPE)
    for k,im in shot_frames(c,i): enc.stdin.write(im.tobytes())
    enc.stdin.close();enc.wait()
    if enc.returncode: raise RuntimeError('encode failed '+out)
    os.replace(tmp,out)
    return i

# ---------- sound ----------
def pcm(path,tin,dur,af=None):
    cmd=['ffmpeg','-v','error','-ss',f'{tin:.3f}','-t',f'{dur:.3f}','-i',path,'-vn','-ac','2','-ar',str(SR)]+(['-af',af] if af else [])+['-f','f32le','-']
    return np.frombuffer(subprocess.run(cmd,capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
def mix(c):
    total=c['_total'];N=int(total*SR);B=60/c['bpm'];t0=max(0,c.get('musicStart',0))
    mus=np.zeros((N,2),np.float32);m=pcm(P(c,c['music']),t0,total);mus[:len(m)]=m[:N]
    mus*=c.get('musicGain',0.85)
    env=np.ones(N,np.float32);voice=np.zeros((N,2),np.float32);sfx=np.zeros((N,2),np.float32)
    def add(buf,at,x,g=1.0):
        i=int(at*SR);i0=max(0,i);x=x[i0-i:];x=x[:N-i0]
        if len(x): buf[i0:i0+len(x)]+=(x if x.ndim==2 else x[:,None])*g
    for i,s in enumerate(c['shots']):
        dur=s['_n']/c['fps'];a=s.get('sound')
        if a:
            x=pcm(P(c,s['src']),s['in'],dur*s.get('speed',1.0),'highpass=f=110,afftdn=nr=10:nf=-32')
            loud=np.percentile(np.abs(x),99.3)+1e-6;x*=min(a.get('peak',0.62)/loud,14)
            r=int(0.07*SR);x[:r]*=np.linspace(0,1,r)[:,None];x[-r:]*=np.linspace(1,0,r)[:,None];add(voice,s['_t'],x)
            duck=a.get('duck',0.24);i0,i1=int(s['_t']*SR),int(min(total,s['_t']+dur)*SR);r=int(0.18*SR)
            e=np.ones(N,np.float32);j0=max(0,i0-r);e[j0:i0]=np.linspace(1,duck,i0-j0);e[i0:i1]=duck;j1=min(N,i1+r);e[i1:j1]=np.linspace(duck,1,j1-i1);env=np.minimum(env,e)
        tr=s.get('trans')
        if i and tr in('whipL','whipR','zoom','slideUp','blur'): add(sfx,s['_t']-0.1,vlog_sfx.make('swish' if tr in('slideUp','blur') else 'whoosh'),0.55)
        for q in s.get('sfx',[]): add(sfx,s['_t']+q['t'],vlog_sfx.make(q['name']),q.get('gain',1.0))
    f=int(c.get('musicFade',1.2)*SR);env[-f:]*=np.linspace(1,0,f)
    y=mus*env[:,None]+voice+sfx*c.get('sfxGain',0.7)
    k=np.abs(y)>0.8;y[k]=np.sign(y[k])*(0.8+0.19*np.tanh((np.abs(y[k])-0.8)/0.19))
    out=os.path.join(c['_base'],'seg','mix.f32');y.astype(np.float32).tofile(out);return out

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('plan');a.add_argument('--only');a.add_argument('--stills');a.add_argument('--workers',type=int,default=2);a.add_argument('--audio-only',action='store_true');a.add_argument('--resume',action='store_true',help='keep segments newer than the plan and this script');a=a.parse_args()
    c=load(a.plan);os.makedirs(os.path.join(c['_base'],'seg'),exist_ok=True)
    if a.stills:
        want=[float(x) for x in a.stills.split(',')];tiles=[]
        for tm in want:
            i=max(j for j,s in enumerate(c['shots']) if s['_t']<=tm);kk=min(c['shots'][i]['_n']-1,int((tm-c['shots'][i]['_t'])*c['fps']))
            for k,im in shot_frames(c,i):
                if k==kk: tiles.append(im.resize((640,360)));break
        S=Image.new('RGB',(1920,360*((len(tiles)+2)//3)))
        for j,t in enumerate(tiles): S.paste(t,((j%3)*640,(j//3)*360))
        S.save(os.path.join(c['_base'],'an','stills.jpg'),quality=87);print(os.path.join(c['_base'],'an','stills.jpg'));sys.exit()
    idx=[int(x) for x in a.only.split(',')] if a.only else list(range(len(c['shots'])))
    if a.resume:
        new=max(os.path.getmtime(a.plan),os.path.getmtime(__file__))
        idx=[i for i in idx if not (os.path.exists(f"{c['_base']}/seg/{i:03d}.mp4") and os.path.getmtime(f"{c['_base']}/seg/{i:03d}.mp4")>new)]
        print('to render:',len(idx),flush=True)
    if not a.audio_only:
        with Pool(a.workers) as pool:
            for n,i in enumerate(pool.imap_unordered(segment,[(os.path.abspath(a.plan),i) for i in idx])): print(f'{n+1}/{len(idx)} shot {i}',flush=True)
    au=mix(c);lst=os.path.join(c['_base'],'seg','list.txt')
    open(lst,'w').write(''.join(f"file '{i:03d}.mp4'\n" for i in range(len(c['shots']))))
    out=P(c,c['out']);os.makedirs(os.path.dirname(out),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-f','f32le','-ar',str(SR),'-ac','2','-i',au,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',out],check=True)
    print('done',out,round(c['_total'],2))
