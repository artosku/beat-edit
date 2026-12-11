import sys,subprocess,numpy as np
from scipy.signal import stft,find_peaks,butter,sosfilt
from PIL import Image,ImageDraw
path,t0,t1,bpm,off,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),sys.argv[6]
sr=22050
raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout
x=np.frombuffer(raw,np.float32)
seg=x[int(t0*sr):int(t1*sr)]
hop=128
f,t,Z=stft(seg,sr,nperseg=1024,noverlap=1024-hop)
M=np.log1p(np.abs(Z)*20)
def flux(lo,hi):
    m=M[(f>=lo)&(f<hi)]; d=np.maximum(0,np.diff(m,axis=1,prepend=m[:,:1])).sum(0); return d/(d.max()+1e-9)
bands=[('low',20,150),('mid',150,2000),('high',2000,11000)]
W,H=1600,120
img=Image.new('RGB',(W,H*4),'black');dr=ImageDraw.Draw(img)
def X(s): return int((s-t0)/(t1-t0)*W)
beat=60/bpm
k=int(np.ceil((t0-off)/beat))
while off+k*beat<t1:
    s=off+k*beat; dr.line([(X(s),0),(X(s),H*4)],fill=(255,80,80) if k%4==0 else (80,80,80)); 
    if k%4==0: dr.text((X(s)+2,2),f'b{k//4} {s:.2f}',fill='white')
    k+=1
for i,(n,lo,hi) in enumerate(bands):
    fl=flux(lo,hi); dr.text((4,i*H+16),n,fill='yellow')
    for j in range(len(fl)):
        xx=X(t0+t[j]-0.012); dr.line([(xx,(i+1)*H),(xx,(i+1)*H-int(fl[j]*H*.9))],fill=(0,220,255))
    pk,_=find_peaks(fl,height=0.35,distance=20)
    ph=[]
    for p in pk:
        b=(t0+t[p]-0.012-off)/beat; ph.append((round(b/4,3),round(float(fl[p]),2),round((b*2-round(b*2))/2*beat*1000)))
    print(n,'(bar,strength,ms off 8th)',ph)
w=len(seg)//W
for j in range(W):
    c=seg[j*w:(j+1)*w]; r=np.sqrt((c**2).mean()); dr.line([(j,H*3.5-r*H),(j,H*3.5+r*H)],fill=(180,255,180))
img.save(out)
