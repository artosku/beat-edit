# v5: scene changes exactly as the approved beat sheet (beatsheet.json)
import json,numpy as np
rows=json.load(open('beatsheet.json',encoding='utf-8'))
c=json.load(open('ramp.v4.json',encoding='utf-8'));W=json.load(open('an/words.v4.json',encoding='utf-8'))
END=c['end']
# row: (src start, src end)
SPAN={1:(68.05,68.85),2:(69.47,70.05),3:(107.2,108.0),4:(227.0,227.65),5:(82.0,83.0),6:(73.9,74.65),7:(74.98,75.42),8:(167.5,168.2),9:(165.15,165.62),
10:(178.95,180.75),11:(170.35,170.85),12:(98.9,99.27),13:(172.0,172.9),14:(87.8,88.9),15:(228.4,229.15),16:(229.75,230.5),17:(231.95,232.65),18:(111.4,112.7),19:(63.2,63.9),20:(86.4,87.1),
21:(164.0,164.92),22:(28.0,28.7),23:(29.2,30.36),24:(233.55,234.05),25:(236.0,236.95),26:(287.76,288.45),27:(288.47,288.9),28:(89.75,90.1),29:(90.82,91.32),30:(92.02,92.52),
31:(83.3,83.95),32:(94.45,95.15),33:(89.0,89.55),34:(174.45,176.0),35:(84.3,85.1),36:(290.86,291.6),37:(291.85,293.2),38:(293.5,294.08),39:(180.8,181.3),40:(79.6,80.3),
41:(280.95,281.45),42:(69.5,70.48)}
TR={'larut':'dissolve','kilau es':'frost','sapuan cahaya':'swipe','zoom tembus':'zoom'}
PUNCH={12:(1.24,1.29,[0.4,0.5]),25:(1.17,1.23,[0.45,0.45]),27:(1.18,1.23,[0.55,0.42]),37:(1.12,1.2,[0.5,0.5])}
FOCUS={2:[0.55,0.42],7:[0.35,0.45],16:[0.45,0.38],26:[0.55,0.42],42:[0.46,0.37]}
shots=[];T=[]
for k,r in enumerate(rows):
    tr=TR.get(r['tr']);T.append(26.0 if k==0 else r['t']-(0.16 if tr else 0.04))
T.append(END)
push=0
for k,r in enumerate(rows):
    n=k+1;a,b=SPAN[n];d=T[k+1]-T[k];tr=TR.get(r['tr']);av=(b-a)/d
    t=np.linspace(0,1,401)
    kk=0.18 if d>=0.8 and av*0.82>=0.36 else 0.0          # a touch quicker on the cut, softer after
    v=1+kk-2*kk/(1+np.exp(-(t-0.35)/0.1));p=np.concatenate([[0],np.cumsum((v[1:]+v[:-1])/2)]);p/=p[-1]
    keys=[[round(float(u),4),round(float(a+(b-a)*np.interp(u,t,p)),4)] for u in np.linspace(0,1,17)]
    if n in PUNCH: z0,z1,fo=PUNCH[n]
    else:
        amt=min(0.07,0.025+0.022*d);z0,z1=(1.0,1+amt) if push%3!=1 else (1+amt,1.0);push+=1;fo=FOCUS.get(n,[0.5,0.45])
    fx=['flash'] if r['tr']=='kilat' else (['frost'] if r['tr']=='beku' else [])
    sp=np.diff([q[1] for q in keys])/(d/16)
    s={'at':round(float(T[k]),3),'keys':keys,'zoom':[round(z0,3),round(z1,3)],'focus':fo,'fx':fx,'smooth':bool(np.percentile(sp,10)<0.93),'note':f"{n}. {r['word']}: {r['scene']}"}
    if tr: s['trans']=tr
    if 'frost' in fx: s['frostAt']=round(r['t']+0.1,2)
    shots.append(s)
    print(f"{n:2d} {s['at']-26:6.2f} {d:4.2f}s speed {sp.min():.2f}-{sp.max():.2f} {tr or ''} {' '.join(fx)}")
c.update(out='out/tsaritsa_snowman_v5.mp4',shots=shots)
json.dump(c,open('ramp.v5.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
