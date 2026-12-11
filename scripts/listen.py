"""Listen to the original audio of many clips: loudness, speech (local faster-whisper, no upload) and loud moments (laughs, shouts).
    python listen.py <folder-or-clips.json> --out DIR [--model small] [--lang id]"""
import argparse,json,os,subprocess,numpy as np
from faster_whisper import WhisperModel
a=argparse.ArgumentParser();a.add_argument('src');a.add_argument('--out',required=True);a.add_argument('--model',default='small');a.add_argument('--lang',default='id');a=a.parse_args()
cj=a.src if a.src.endswith('.json') else os.path.join(a.out,'clips.json')
clips=json.load(open(cj));m=WhisperModel(a.model,device='cpu',compute_type='int8',cpu_threads=8);res=[]
for c in clips:
    raw=subprocess.run(['ffmpeg','-v','error','-i',c['file'],'-vn','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(raw,np.float32)
    if len(x)<8000: continue
    n=3200;r=np.sqrt((x[:len(x)//n*n].reshape(-1,n)**2).mean(1));db=20*np.log10(r+1e-6)
    peaks=[round(i*0.2,1) for i in np.argsort(db)[::-1][:4] if db[i]>np.median(db)+9]
    segs,_=m.transcribe(x,language=a.lang,vad_filter=True,beam_size=3,condition_on_previous_text=False)
    sp=[{'in':round(s.start,2),'out':round(s.end,2),'text':s.text.strip(),'conf':round(float(np.exp(s.avg_logprob)),2),'nospeech':round(s.no_speech_prob,2)} for s in segs]
    res.append({'name':c['name'],'file':c['file'],'db':round(float(np.median(db)),1),'max_db':round(float(db.max()),1),'loud_at':sorted(peaks),'speech':sp})
    t=' | '.join(f"{s['in']}-{s['out']} ({s['conf']}) {s['text']}" for s in sp)
    print(f"{c['name']} med {res[-1]['db']} max {res[-1]['max_db']} loud@{res[-1]['loud_at']}  {t}",flush=True)
    json.dump(res,open(os.path.join(a.out,'listen.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
