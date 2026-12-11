import json,numpy as np
from scipy.interpolate import PchipInterpolator
W=json.load(open('an/words.v4.json',encoding='utf-8'));LEAD=0.07;END=70.0
# first word of the phrase, src start, (key word index, source time of the action) or None, src end, camera z0,z1, focus, fx, note
L=[(None,107.2,None,108.75,1.00,1.05,[0.55,0.40],[],'menengadah'),
(3,227.0,None,228.35,1.07,1.00,[0.45,0.45],[],'ditinggalkan: menjauh (kamera mundur)'),
(8,73.9,(11,75.2),75.38,1.00,1.06,[0.36,0.60],[],'kilau salju jatuh di jari tepat di kata air'),
(12,167.18,None,169.45,1.00,1.06,[0.40,0.60],[],'telapak menempel pada kristal'),
(17,165.12,None,167.04,1.00,1.07,[0.50,0.38],[],'memeluk diri'),
('t38.40',170.35,None,171.55,1.00,1.05,[0.50,0.45],[],'jeda: dunia kristal'),
(22,228.4,(26,229.9),230.7,1.00,1.06,[0.45,0.38],[],'I want you to know: menoleh, mata bertemu saat know'),
(27,231.95,None,233.3,1.00,1.05,[0.55,0.45],[],'that Im never leaving: dua dirinya'),
(31,63.2,None,64.4,1.00,1.05,[0.62,0.50],[],'rindu salju'),
(36,163.4,None,164.75,1.00,1.07,[0.45,0.50],['frost'],'membeku tepat di kata freezing'),
(41,28.0,None,29.28,1.08,1.00,[0.50,0.58],[],'rumah: kotanya (kamera mundur)'),
(46,224.38,None,225.85,1.06,1.00,[0.50,0.55],[],'segala musim'),
(51,233.5,None,235.4,1.00,1.07,[0.40,0.55],[],'tombak diangkat'),
(54,287.76,(55,288.3),288.88,1.08,1.02,[0.55,0.40],[],'mata terbuka sebelum puncak'),
(56,89.75,None,90.72,1.00,1.05,[0.50,0.40],['flash'],'PUNCAK: ultimate, mahkota menyala'),
(58,90.8,None,91.32,1.04,1.00,[0.50,0.45],[],'below: pedang es raksasa di langit'),
(59,91.6,None,92.5,1.00,1.05,[0.50,0.55],[],'zero: ledakan es'),
(60,83.28,None,84.2,1.00,1.06,[0.45,0.40],[],'bersembunyi'),
(65,174.45,None,176.3,1.07,1.01,[0.45,0.45],[],'senyum selamanya'),
(69,84.24,(72,84.85),85.15,1.00,1.05,[0.50,0.45],[],'sayap mekar di kata fun'),
(73,290.86,None,292.72,1.00,1.07,[0.50,0.50],[],'north pole: lingkaran sihir bintang mengisi'),
(79,292.74,None,293.43,1.04,1.10,[0.50,0.50],[],'menahan, lalu impact'),
(83,293.5,None,294.08,1.00,1.04,[0.50,0.50],['flash'],'day: laser dilepaskan'),
('t65.00',178.95,None,179.95,1.00,1.06,[0.34,0.40],[],'mata terpejam: jangan menangis'),
(90,280.95,None,282.15,1.00,1.06,[0.40,0.45],[],'cahaya perayaan'),
('t68.30',69.45,None,70.48,1.04,1.13,[0.46,0.37],[],'penutup: tatapan')]
TR={'ditinggalkan':'dissolve','kilau':'veil','telapak':'dissolve','memeluk':'veil','jeda':'dissolve','I want':'frost','that Im':'swipe','rindu':'zoom','membeku':'veil','rumah':'frost','segala':'swipe','tombak':'zoom','senyum selamanya':'veil','mata terpejam':'dissolve','penutup':'veil'}
tr=lambda note:next((v for k,v in TR.items() if note.startswith(k)),None)
T=[]
for x in L: lead=0.16 if tr(x[-1]) else LEAD;T.append(26.0 if x[0] is None else (float(x[0][1:])-lead if isinstance(x[0],str) else W[x[0]]['s']-lead))
T.append(END);shots=[];bad=0
for n,(w,a,hit,b,z0,z1,fo,fx,note) in enumerate(L):
    d=T[n+1]-T[n]
    t=np.linspace(0,d,601);av=(b-a)/d
    if hit:                                   # faster up to the action, softer after it, speed change blended over 0.3 s
        th=min(max(W[hit[0]]['s']-T[n],0.15*d),0.9*d);v=np.where(t<th,(hit[1]-a)/th,(b-hit[1])/(d-th))
    else:
        k_=0.22 if av*0.78>=0.42 else max(0,1-0.45/av)
        v=av*(1+k_-2*k_/(1+np.exp(-(t-d*0.35)/0.12)))
    win=int(0.3/d*600)|1;v=np.convolve(np.pad(v,win//2,mode='edge'),np.ones(win)/win,mode='valid')
    pos=np.concatenate([[0],np.cumsum((v[1:]+v[:-1])/2*(d/600))]);pos*=(b-a)/pos[-1];v=np.diff(a+pos)/np.diff(t)
    keys=[[round(float(q),4),round(float(a+np.interp(q*d,t,pos)),4)] for q in np.linspace(0,1,25)]
    sh={'at':round(T[n],3),'keys':keys,'zoom':[z0,z1],'focus':fo,'fx':fx,'smooth':float(np.percentile(v,10))<0.93,'note':note}
    if tr(note): sh['trans']=tr(note)
    if 'frost' in fx: sh['frostAt']=W[40]['s']-0.05
    shots.append(sh);flag='' if v.min()>=0.42 and v.max()<=2.3 else '  !! speed';bad+=bool(flag)
    print(f"{n+1:2d} {T[n]-26:5.2f} {d:4.2f}s speed {v.min():.2f}-{v.max():.2f}{flag}  {note}")
c=json.load(open('ramp.v2.json',encoding='utf-8'))
c["lyricStyle"]={"idle":[176,204,240],"idleAlpha":168}
c['tail']={'cut':68.48,'seconds':1.52}
c.update(end=END,words='an/words.v4.json',out='out/tsaritsa_snowman_v4.mp4',calm=True,snow=35,lyricSize=86,shots=shots)
json.dump(c,open('ramp.v4.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
