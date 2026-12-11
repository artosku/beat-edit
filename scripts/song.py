"""Song structure for a beat edit: beat grid, energy per bar (slow / build / peak), suggested windows, onset plot.
    python song.py <music> --out DIR [--len 20] [--bpm 70,180]"""
import argparse,json,os,subprocess,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from beat_analyze import analyze
a=argparse.ArgumentParser();a.add_argument('music');a.add_argument('--out',required=True);a.add_argument('--len',type=float,default=20);a.add_argument('--bpm',default='70,180');a=a.parse_args()
os.makedirs(a.out,exist_ok=True)
d=analyze(a.music,tuple(map(float,a.bpm.split(','))))
json.dump(d,open(os.path.join(a.out,'beatmap.json'),'w'),indent=1)
beat=60/d['bpm'];bars=d['bars'];en=[b['energy'] for b in bars];ref=sorted(en)[int(len(en)*.85)]
print(f"bpm {d['bpm']}  offset {d['offset']}  beat {beat:.4f}s")
print('energy per bar (bar@sec: % of loud):');print('  '+'  '.join(f"{b['bar']}@{b['t']}:{int(100*b['energy']/ref)}" for b in bars))
# peak = a bar clearly louder than the 1-4 bars before it; score favours a long calm lead-in then a sustained loud part
nb=int(a.len/(4*beat));found=[]
for p in range(2,len(bars)-2):
    before=en[max(0,p-4):p];after=en[p:p+4]
    if p*4*beat<0.4*a.len or en[p]<1.15*en[p-1] or sum(after)/len(after)<0.75*ref: continue
    score=sum(after)/len(after)-sum(before)/len(before)+(ref-min(before))*0.5
    start=max(0,p-nb//2);found.append((score,p,start))
print(f'\nsuggested windows (~{a.len:.0f}s, half calm/build then peak):')
for s,p,start in sorted(found,reverse=True)[:3]:
    t0=bars[start]['t'];print(f"  startBeat {start*4:4d} ({t0:.2f}s) -> peak near bar {p} ({bars[p]['t']:.2f}s, {bars[p]['t']-t0:.1f}s into the video)  score {s:.0f}")
if found:
    s,p,start=max(found);lo=bars[start]['t'];hi=min(lo+a.len+6,bars[-1]['t']+4*beat);png=os.path.join(a.out,'onsets.png')
    subprocess.run([sys.executable,os.path.join(HERE,'onsets.py'),a.music,str(lo),str(hi),str(d['bpm']),str(d['offset']),png],stdout=subprocess.DEVNULL,check=True)
    print('\nplot:',png,'(LOOK at it: the real drop is the first strong hit in low+mid, it may sit 1-3 beats after the bar line)')
