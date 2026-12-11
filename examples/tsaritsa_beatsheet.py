import json,subprocess,numpy as np
from scipy.signal import stft,find_peaks
from PIL import Image,ImageDraw,ImageFont
W=json.load(open('an/words.v4.json',encoding='utf-8'));sr=22050;START,END=26.0,70.0
def flux(af):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','src/music.mp3','-ac','1','-ar',str(sr),'-af',af,'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
    f,t,Z=stft(x,sr,nperseg=1024,noverlap=896);M=np.log1p(np.abs(Z)*30);d=np.maximum(0,np.diff(M,axis=1,prepend=M[:,:1])).sum(0)
    loc=np.array([d[i]/(np.percentile(d[max(0,i-520):i+520],97)+1e-9) for i in range(len(d))]);pk,_=find_peaks(loc,height=0.3,distance=14);return t[pk]-0.012,loc[pk]
V=flux('highpass=f=300,lowpass=f=3400');L=flux('lowpass=f=160');H=flux('highpass=f=2500')
def near(P,t,w=0.12):
    i=np.where(np.abs(P[0]-t)<=w)[0]
    if not len(i): return None,0.0
    k=max(i,key=lambda k:P[1][k]-abs(P[0][k]-t)*3);return float(P[0][k]),float(P[1][k])
# (word index or time, src start, majestic scene, transition)
R=[(26.0,68.05,'Ratu sendirian di ujung tebing di atas awan','muncul dari gelap'),
(1,69.47,'Tatapan dingin jarak dekat','potong'),(2,107.2,'Profil menengadah, salju','potong'),(4,227.0,'Punggung berjalan menjauh','potong'),(7,82.0,'Melangkah di danau es','potong'),
(9,73.9,'Tangan menadah salju','potong'),(11,74.95,'Kilau jatuh di ujung jari','potong'),(13,167.5,'Telapak menempel pada kristal','potong'),(15,165.15,'Terkurung kristal raksasa','potong'),(16,178.95,'Profil anggun, mata terpejam','larut'),
(18,170.35,'Dunia kristal dengan tongkat kerajaan','potong'),(20,99.0,'Mengarahkan bintang es','potong'),(21,172.0,'Berdiri di pusaran serpihan kristal','potong'),(38.40,88.0,'Jeda: mantel bulu kebesaran, wajah ratu','larut'),
(23,228.4,'Mulai menoleh dari balik bahu','kilau es'),(26,229.8,'Mata menatap penonton','potong'),(28,231.95,'Dua dirinya berhadapan','sapuan cahaya'),(30,111.4,'Berdiri di hadapan kristal raksasa','potong'),
(35,63.2,'Di puncak salju menghadap bintang','zoom tembus'),(37,86.4,'Pose patung pucat bermahkota','potong'),(40,164.0,'Singgasana kristal membeku','beku'),
(44,28.0,'Kotanya terbentang di bawah','kilau es'),(46,29.25,'Ratu memandang rakyatnya dari belakang','potong'),(52,233.55,'Tombak kerajaan di aula gelap','potong'),(53,236.0,'Tombak diarahkan, maju','potong'),(54,287.76,'Mata terbuka, tajam','potong'),(55,288.45,'Tatapan penuh kuasa','potong'),
(56,89.75,'ULTIMATE: mahkota cahaya menyala','kilat'),(57,90.82,'ULTIMATE: pedang es raksasa di langit','potong'),(59,92.05,'ULTIMATE: ledakan es','potong'),(61,83.3,'Berselubung bayangan ungu','potong'),(64,94.45,'Menari di tengah pertempuran','potong'),
(66,88.95,'Mengulurkan tangan bermahkota cahaya','larut'),(68,174.45,'Mata terpejam di dunia kristal','potong'),(72,84.35,'Sayap cahaya mekar','potong'),
(74,290.86,'PAMUNGKAS: lingkaran sihir terbentuk','potong'),(77,291.85,'PAMUNGKAS: bintang utara mengisi','potong'),(83,293.5,'PAMUNGKAS: laser dilepaskan','kilat'),
(86,180.8,'Hening: profil terpejam','larut'),(88,80.05,'Menari di bawah mahkota cahaya','potong'),(91,280.95,'Cahaya es di tangannya','potong'),(92,69.5,'Penutup: tatapan panjang Yang Mulia','larut')]
rows=[]
for w,src,scene,tr in R:
    if isinstance(w,float): t=w;word='(buka)' if w==START else '(jeda instrumen)';idx=None
    else: t=W[w]['s'];idx=w;word=W[w]['w'].strip(',.').lower()+(' '+W[w+1]['w'].strip(',.').lower() if w in(44,46) else '')
    hit=t
    if idx is not None:
        v,sv=near(V,t)
        if v is not None: hit=v
    d,sd=near(L,hit,0.09);s,ss=near(H,hit,0.09)
    beat='vokal + bass' if sd>0.45 else ('vokal + pukulan' if ss>0.55 else 'vokal')
    if idx is None: beat='musik'
    rows.append(dict(i=idx,t=round(hit,2),word=word,src=src,scene=scene,tr=tr,beat=beat,shift=round((hit-t)*1000)))
for k,r in enumerate(rows):
    r['v']=round(r['t']-START,2);r['dur']=round((rows[k+1]['t'] if k+1<len(rows) else END)-r['t'],2)
json.dump(rows,open('beatsheet.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
md=['# Lembar ketukan Tsaritsa v5 (untuk ACC)','','| # | video (dtk) | lama | kata pemicu | ketukan | adegan | sumber trailer | masuk |','|---|---|---|---|---|---|---|---|']
md+=[f"| {k+1} | {r['v']:.2f} | {r['dur']:.2f} | {r['word']} | {r['beat']} | {r['scene']} | {int(r['src']//60)}:{r['src']%60:05.2f} | {r['tr']} |" for k,r in enumerate(rows)]
open('beatsheet.md','w',encoding='utf-8').write('\n'.join(md)+'\n')
T='C:/Users/andi.pramana/Documents/project/coba-video-3d/beatedit/genshin73/src/trailer.mp4';tw,th=384,216;C=6;f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',17)
S=Image.new('RGB',(C*tw,((len(rows)+C-1)//C)*(th+30)),(12,16,28))
for k,r in enumerate(rows):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(r['src']+min(0.3,r['dur']*0.4)),'-i',T,'-frames:v','1','-vf',f'scale={tw}:{th}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    x,y=(k%C)*tw,(k//C)*(th+30);S.paste(Image.frombytes('RGB',(tw,th),raw),(x,y+30));ImageDraw.Draw(S).text((x+8,y+5),f"{k+1}.  {r['v']:.1f}s  {r['word']}",font=f,fill=(190,222,255))
S.save('storyboard.jpg',quality=88)
print(len(rows),'adegan');du=[r['dur'] for r in rows];print('lama adegan min %.2f median %.2f maks %.2f'%(min(du),np.median(du),max(du)))
import collections;print(collections.Counter(r['beat'] for r in rows))
for k,r in enumerate(rows): print(k+1,r['v'],r['dur'],r['word'],'|',r['beat'],'| geser',r['shift'])
