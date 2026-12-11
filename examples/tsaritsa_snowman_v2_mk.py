import json,numpy as np
W=json.load(open('an/words.v2.json',encoding='utf-8'))
def at(i,v): W[i]['s']=v
at(0,26.17);at(1,27.0);at(16,33.8);at(17,35.52)
for i,w in enumerate(W):
    n=W[i+1]['s'] if i+1<len(W) else w['s']+0.6
    w['e']=round(min(max(w['e'],w['s']+0.2),n),3) if n>w['s']+0.05 else round(w['s']+0.2,3)
json.dump(W,open('an/words.v3.json','w',encoding='utf-8'),indent=0,ensure_ascii=False)
KEY={1,4,9,13,15,16,19,21,26,29,30,35,37,40,45,50,55,57,59,64,68,72,78,83,86,88,91,92}
# (first word index or time, src_from, src_to, zoom0, zoom1, focus, fx, note)
L=[(26.0,107.2,108.8,1.00,1.07,[0.55,0.40],[],'menengadah, jangan menangis'),
(3,227.0,228.35,1.04,1.00,[0.45,0.45],[],'punggung menjauh: jangan pergi'),
(8,73.65,74.65,1.00,1.12,[0.34,0.62],[],'salju meleleh di tangan'),
(12,167.4,169.42,1.00,1.10,[0.40,0.60],[],'tangan tertahan kristal'),
(17,165.12,167.04,1.02,1.16,[0.50,0.38],[],'memeluk diri sendiri'),
(38.40,228.35,231.1,1.00,1.10,[0.45,0.38],[],'satu tarikan: menoleh sampai menatap'),
(28,231.95,233.3,1.03,1.10,[0.55,0.45],[],'tidak pergi: dua dirinya'),
(32,63.2,64.25,1.00,1.12,[0.62,0.50],[],'rindu salju'),
(36,163.4,164.75,1.00,1.14,[0.45,0.50],['frost'],'membeku'),
(41,28.0,29.28,1.10,1.00,[0.50,0.58],[],'rumah: kotanya'),
(46,224.38,225.85,1.12,1.00,[0.50,0.55],[],'segala musim'),
(51,233.5,235.4,1.00,1.14,[0.40,0.55],[],'ayo: tombak diangkat'),
(54,287.74,288.88,1.16,1.04,[0.55,0.40],[],'mata terbuka'),
(56,79.34,81.08,1.00,1.06,[0.50,0.45],['flash'],'PUNCAK: menari di es'),
(60,83.28,84.2,1.04,1.14,[0.45,0.40],[],'bersembunyi dari cahaya'),
(65,174.45,176.3,1.14,1.03,[0.45,0.45],[],'senyum: cinta selamanya'),
(69,84.24,85.15,1.00,1.10,[0.50,0.45],[],'sayap cahaya'),
(73,109.95,111.9,1.00,1.12,[0.40,0.55],[],'menuju bintang kristal'),
(79,87.9,89.45,1.06,1.00,[0.55,0.42],[],'hari yang terang'),
(84,178.95,180.35,1.00,1.10,[0.34,0.40],[],'jangan menangis: mata terpejam'),
(90,280.95,282.2,1.00,1.10,[0.40,0.45],['flash'],'cahaya perayaan'),
(92,69.47,69.95,1.08,1.18,[0.46,0.37],[],'tatapan penutup')]
LEAD=0.034;END=68.5
T=[x[0]-LEAD if isinstance(x[0],float) else W[x[0]]['s']-LEAD for x in L];T[0]=26.0;T.append(END);shots=[]
for n,(w,a,b,z0,z1,fo,fx,note) in enumerate(L):
    d=T[n+1]-T[n];av=(b-a)/d;u=np.linspace(0,1,13)
    if av<0.97:
        v1=max(0.5,av-0.12);v0=min(2.0,v1+max(0,av-v1)/0.1793);vel=v1+(v0-v1)*np.exp(-np.linspace(0,1,601)/0.18)
    else: vel=np.full(601,av)
    cum=np.concatenate([[0],np.cumsum((vel[1:]+vel[:-1])/2*d/600)]);cum*= (b-a)/cum[-1]
    keys=[[round(float(q),4),round(float(a+np.interp(q,np.linspace(0,1,601),cum)),4)] for q in u]
    steps=[[round(q['s']-LEAD-T[n],3),0.07 if i in KEY else 0.025] for i,q in enumerate(W) if T[n]-0.01<=q['s']-LEAD<T[n+1]-0.1]
    sl=float(vel.min())
    shots.append({'at':round(T[n],3),'keys':keys,'zoom':[z0,z1],'focus':fo,'fx':fx,'steps':steps,'smooth':sl<0.93,'note':note})
    print(f"{n+1:2d} video {T[n]-26:5.2f}  {d:4.2f}s  kecepatan {vel[0]:.2f} > {vel[-1]:.2f}  zoom-step {len(steps)}  {note}")
c=json.load(open('ramp.json',encoding='utf-8'))
c.update(words='an/words.v3.json',out='out/tsaritsa_snowman_v2.mp4',start=26.0,end=END,accentZoom=0.0,snow=45,lyricSize=76,lyricY=0.87,scrim=0.46,fadeOut=0.3,audioFade=0.15,shots=shots)
json.dump(c,open('ramp.v2.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
