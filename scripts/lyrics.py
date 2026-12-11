"""Word timings of the singing, taken from the user's own audio file with local faster-whisper (nothing is uploaded, nothing is typed from memory).
    python lyrics.py <song> --from 24 --to 72 --out an/words.json [--model medium] [--lang en]"""
import argparse,json,subprocess,numpy as np
from faster_whisper import WhisperModel
a=argparse.ArgumentParser();a.add_argument('song');a.add_argument('--from',dest='a',type=float,default=0);a.add_argument('--to',dest='b',type=float,required=True);a.add_argument('--out',required=True);a.add_argument('--model',default='medium');a.add_argument('--lang',default='en');a=a.parse_args()
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a.a),'-t',str(a.b-a.a),'-i',a.song,'-ac','1','-ar','16000','-af','highpass=f=180,lowpass=f=6000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
m=WhisperModel(a.model,device='cpu',compute_type='int8',cpu_threads=6)
segs,_=m.transcribe(x,language=a.lang,beam_size=5,word_timestamps=True,condition_on_previous_text=False,vad_filter=False)
W=[]
for i,s in enumerate(segs):
    for w in s.words: W.append({'w':w.word.strip(),'s':round(w.start+a.a,2),'e':round(w.end+a.a,2),'p':round(w.probability,2),'line':i})
json.dump(W,open(a.out,'w',encoding='utf-8'),indent=0,ensure_ascii=False)
print(len(W),'words,',len({w['line'] for w in W}),'lines')
for w in W: print(f"{w['line']:2d} {w['s']:6.2f}-{w['e']:6.2f} {w['p']:.2f} {w['w']}")
