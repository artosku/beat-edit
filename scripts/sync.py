"""Measure how close each cut of an edit plan is to a real onset in the music.
    python sync.py edit.json          report
    python sync.py edit.json --snap   move cuts that miss onto the real hit (within 0.32 s, the hit after a gap preferred), saved into edit.json"""
import json,os,subprocess,sys,numpy as np
from scipy.signal import stft,find_peaks
c=json.load(open(sys.argv[1],encoding='utf-8'));base=os.path.dirname(os.path.abspath(sys.argv[1]));sr=22050;beat=60/c['bpm']
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',os.path.join(base,c['music']),'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
f,t,Z=stft(x,sr,nperseg=1024,noverlap=896);M=np.log1p(np.abs(Z)*20);fl=np.maximum(0,np.diff(M,axis=1,prepend=M[:,:1])).sum(0)
loc=np.array([fl[i]/(np.percentile(fl[max(0,i-690):i+690],98)+1e-9) for i in range(len(fl))])
pk,_=find_peaks(loc,height=0.35,distance=12);on=t[pk]-0.012
t0=max(0,c['offset']+c['startBeat']*beat);cum=0;n=hit=0;miss=[]
for s in c['shots']:
    at=t0+cum*beat;cum+=s['beats']
    if at-t0<0.05: continue
    d=float(np.min(np.abs(on-at)));n+=1
    if d<=0.06: hit+=1
    else: miss.append((round(at-t0,2),int(d*1000),s.get('note','')))
print(f'cuts on a real onset (within 60 ms): {hit}/{n}')
for m in miss: print('  video t=%.2f  nearest onset %d ms  %s'%m)
if '--snap' in sys.argv:
    T=[t0];
    for q in c['shots']: T.append(T[-1]+q['beats']*beat)
    moved=0
    for i in range(1,len(c['shots'])):
        d=on-T[i]
        if np.min(np.abs(d))<=0.06: new=T[i]+d[np.argmin(np.abs(d))]
        else:
            after=d[(d>0)&(d<=0.32)];near=d[np.abs(d)<=0.32]
            if len(after): new=T[i]+after.min()
            elif len(near): new=T[i]+near[np.argmin(np.abs(near))]
            else: continue
            moved+=1
        T[i]=float(new)
    for i,q in enumerate(c['shots']): q['beats']=round((T[i+1]-T[i])/beat,4)
    json.dump(c,open(sys.argv[1],'w',encoding='utf-8'),indent=1,ensure_ascii=False);print('snapped; moved',moved,'cuts. Run again to verify.')
