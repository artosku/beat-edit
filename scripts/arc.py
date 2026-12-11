"""Escalation curve of an edit plan against the music: loudness and cuts per 4 beats, and where the main drop sits.
    python arc.py edit.json          (mark the main drop shot with the word DROP or PUNCAK in its note)"""
import json,os,subprocess,sys,numpy as np
c=json.load(open(sys.argv[1],encoding='utf-8'));base=os.path.dirname(os.path.abspath(sys.argv[1]));sr=22050;B=60/c['bpm']
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',os.path.join(base,c['music']),'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
t0=max(0,c['offset']+c['startBeat']*B);T=[0.0]
for s in c['shots']: T.append(T[-1]+s['beats']*B)
total=T[-1];ref=np.percentile([np.sqrt((x[i:i+sr]**2).mean()) for i in range(0,len(x)-sr,sr//2)],90)
print('video_t  music_t  loud            cuts  first shot in block')
t=0.0
while t<total-0.1:
    e=min(t+4*B,total);seg=x[int((t0+t)*sr):int((t0+e)*sr)];l=float(np.sqrt((seg**2).mean())/ref) if len(seg) else 0
    idx=[i for i in range(len(c['shots'])) if t-0.1<=T[i]<e-0.1]
    print(f"{t:6.1f}  {t0+t:6.1f}  {'#'*int(min(l,1.2)*12):<15} {len(idx):>3}   {c['shots'][idx[0]].get('note','') if idx else ''}");t=e
d=[i for i,s in enumerate(c['shots']) if any(k in s.get('note','') for k in ('DROP','PUNCAK'))]
if d:
    p=T[d[0]]/total*100;print(f'main drop at {T[d[0]]:.1f}s = {p:.0f}% of {total:.1f}s'+('' if 50<=p<=75 else '   !! outside 50-75%: not enough build-up, or not enough peak after it'))
else: print('!! no shot note contains DROP/PUNCAK')
