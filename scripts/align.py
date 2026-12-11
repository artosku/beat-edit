"""Sharpen the word timings from lyrics.py: extra recognition passes (other model / other filtering), median start per word,
then pull each start onto the nearest real vocal attack in the audio.
    python align.py <song> an/words.json --out an/words.v2.json"""
import argparse,json,re,subprocess,numpy as np
from scipy.signal import stft,find_peaks
from faster_whisper import WhisperModel
a=argparse.ArgumentParser();a.add_argument('song');a.add_argument('words');a.add_argument('--out',required=True);a=a.parse_args()
W=json.load(open(a.words,encoding='utf-8'));t0,t1=W[0]['s']-2,W[-1]['e']+1.5
def pcm(af,sr=16000): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(t0),'-t',str(t1-t0),'-i',a.song,'-ac','1','-ar',str(sr),'-af',af,'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
nm=lambda s:re.sub(r'[^a-z]','',s.lower())
cand=[[w['s']] for w in W]
for model,af in (('small','highpass=f=250,lowpass=f=4000'),('small','highpass=f=120,acompressor=threshold=-24dB:ratio=4:makeup=4'),('medium','anull')):
    try:
        m=WhisperModel(model,device='cpu',compute_type='int8',cpu_threads=4)
        segs,_=m.transcribe(pcm(af),language='en',beam_size=3,word_timestamps=True,condition_on_previous_text=False)
        got=[(nm(w.word),w.start+t0) for s in segs for w in s.words];hit=0
        for i,w in enumerate(W):
            near=[t for n,t in got if n==nm(w['w']) and abs(t-w['s'])<0.7]
            if near: cand[i].append(min(near,key=lambda t:abs(t-w['s'])));hit+=1
        print(model,af[:14],'matched',hit,'of',len(W),flush=True);del m
    except Exception as e: print(model,'skipped:',str(e)[:100],flush=True)
sr=22050;x=pcm('highpass=f=300,lowpass=f=3400',sr);f,t,Z=stft(x,sr,nperseg=1024,noverlap=896);M=np.log1p(np.abs(Z)*30)
fl=np.maximum(0,np.diff(M,axis=1,prepend=M[:,:1])).sum(0);loc=np.array([fl[i]/(np.percentile(fl[max(0,i-520):i+520],97)+1e-9) for i in range(len(fl))])
pk,_=find_peaks(loc,height=0.3,distance=14);on=t0+t[pk]-0.012;strength=loc[pk]
out=[];last=0;moves=[]
for i,w in enumerate(W):
    s=float(np.median(cand[i]));near=np.where(np.abs(on-s)<=0.13)[0]
    if len(near): s=float(on[max(near,key=lambda k:strength[k]-abs(on[k]-s)*3)])
    s=max(s,last+0.09);last=s;moves.append(abs(s-w['s']));out.append(dict(w,s=round(s,3),n=len(cand[i])))
for i,w in enumerate(out):
    nxt=out[i+1]['s'] if i+1<len(out) else w['s']+0.8;w['e']=round(min(max(w['e'],w['s']+0.15),nxt) if nxt>w['s'] else w['s']+0.15,3)
json.dump(out,open(a.out,'w',encoding='utf-8'),indent=0,ensure_ascii=False)
print(f'median shift {np.median(moves)*1000:.0f} ms, shifted >150 ms: {sum(m>0.15 for m in moves)} words')
for i,w in enumerate(out): print(i,w['s'],len(cand[i]),w['w'],end='; ')
